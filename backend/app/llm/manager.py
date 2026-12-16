"""Model yöneticisi (F3.3): hangi model hazır, model değişince GPU belleği nasıl yönetilir.

VRAM politikası (PLAN §4.4, RTX 4050 6 GB):
  V1. GPU'da aynı anda en fazla BİR üretim modeli: Ollama modelleri arasında geçerken
      diğeri boşaltılır.
  V2. BİLGE seçilince Ollama sohbet modelleri boşaltılır, sonra llama-server başlatılır ve
      `/health` hazır diyene kadar beklenir ("BİLGE yükleniyor" durumu bildirilir).
  V3. Ollama modeline dönülünce llama-server durdurulur.
  V4. Embedding modeli (embeddinggemma) GPU'da kalır (F0.6 ölçümü: BİLGE ile birlikte
      sığıyor); `ADA_EMBED_NUM_GPU=0` ile CPU'ya alınabilir. Yönetici ona dokunmaz.
BİLGE `bilge_idle_minutes` boyunca kullanılmazsa `shutdown_if_idle()` sunucuyu kapatır.
"""

import logging
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Literal, Protocol

import ollama

from app.core.config import LARGE_MODEL_ID, Settings
from app.core.errors import AppError, ModelUnavailableError
from app.llm.base import GenerationParams, LLMProvider, collect, messages
from app.llm.llamacpp_provider import LlamaCppProvider
from app.llm.ollama_provider import OllamaProvider, model_installed
from app.llm.process import LlamaServerConfig, LlamaServerProcess, find_cuda_bin_dirs
from app.llm.registry import BY_ID, MODELS, ModelSpec

logger = logging.getLogger(__name__)

ModelState = Literal["ready", "loading", "offline", "missing"]
StatusCallback = Callable[[str], None]


@dataclass(frozen=True)
class ModelStatus:
    """Arayüz için: state = ready (kullanılabilir) | loading | offline (sunucu kapalı) |
    missing (bu bilgisayarda yok). loaded: şu an GPU'da mı."""

    id: str
    label: str
    family: str
    state: ModelState
    loaded: bool
    detail: str = ""
    note: str = ""


class ServerProcess(Protocol):
    def start(self) -> None: ...
    def wait_ready(self, timeout: float = ..., interval: float = ...) -> float: ...
    def stop(self, timeout: float = ...) -> None: ...
    def is_running(self) -> bool: ...


class ModelManager:
    def __init__(
        self,
        settings: Settings,
        *,
        ollama_client: Any = None,
        process_factory: Callable[[LlamaServerConfig], ServerProcess] | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.settings = settings
        self._ollama: Any = (
            ollama_client if ollama_client is not None else ollama.Client(host=settings.ollama_host)
        )
        self._process_factory = process_factory or LlamaServerProcess
        self._clock = clock
        self._lock = threading.RLock()
        self._process: ServerProcess | None = None
        self._bilge_loading = False
        self._warming: str | None = None  # F11.2: açılışta ısınan model
        self._last_used: float | None = None
        self.active_model_id: str | None = None

    # ---------------------------------------------------------------- uygunluk
    def spec(self, model_id: str) -> ModelSpec:
        if model_id not in BY_ID:
            raise ModelUnavailableError(detail=f"Bilinmeyen model: {model_id}")
        return BY_ID[model_id]

    def _bilge_config(self) -> LlamaServerConfig | None:
        s = self.settings
        if s.bilge_model_path is None or s.llama_server_path is None:
            return None
        return LlamaServerConfig(
            executable=s.llama_server_path,
            model_path=s.bilge_model_path,
            port=s.llama_server_port,
            ctx=s.llama_server_ctx,
            gpu_layers=s.llama_server_gpu_layers,
            log_path=s.logs_dir / "llama-server.log",
            cuda_bin_dirs=tuple(find_cuda_bin_dirs(s.cuda_bin_dir)),
        )

    def _bilge_missing_reason(self) -> str:
        config = self._bilge_config()
        if config is None:
            return ".env'de ADA_BILGE_MODEL_PATH ve ADA_LLAMA_SERVER_PATH tanımlı değil."
        for path, label in ((config.model_path, "GGUF"), (config.executable, "llama-server")):
            if not path.is_file():
                return f"{label} dosyası bulunamadı: {path}"
        return ""

    def _ollama_snapshot(self) -> tuple[set[str] | None, set[str]]:
        """(indirilmiş modeller ya da Ollama kapalıysa None, GPU'da yüklü modeller)."""
        try:
            installed = {m["model"] for m in self._ollama.list()["models"]}
            loaded = {m["model"] for m in self._ollama.ps()["models"]}
        except Exception:
            return None, set()
        return installed, loaded

    def statuses(self) -> list[ModelStatus]:
        installed, loaded = self._ollama_snapshot()
        result = []
        for spec in MODELS:
            if spec.provider == "ollama":
                if installed is None:
                    state: ModelState = "offline"
                    detail = "Ollama çalışmıyor."
                elif not model_installed(installed, spec.source):
                    state, detail = "missing", f"Kurmak için: ollama pull {spec.source}"
                elif self._warming == spec.id:
                    state, detail = "loading", "Isınıyor…"
                else:
                    state, detail = "ready", ""
                is_loaded = model_installed(loaded, spec.source)
            else:
                reason = self._bilge_missing_reason()
                running = self._process is not None and self._process.is_running()
                if reason:
                    state, detail = "missing", reason
                elif self._bilge_loading:
                    state, detail = "loading", "BİLGE yükleniyor…"
                else:
                    state, detail = "ready", "" if running else "Seçilince yüklenir (~6 sn)."
                is_loaded = running and not self._bilge_loading
            result.append(
                ModelStatus(spec.id, spec.label, spec.family, state, is_loaded, detail, spec.note)
            )
        return result

    # ---------------------------------------------------------------- etkinleştirme
    def ensure_ready(self, model_id: str, on_status: StatusCallback | None = None) -> LLMProvider:
        """Modeli kullanıma hazırlar (VRAM politikasıyla) ve sağlayıcısını döner."""
        spec = self.spec(model_id)
        notify = on_status or (lambda _message: None)
        with self._lock:
            if spec.provider == "llamacpp":
                provider: LLMProvider = self._activate_bilge(notify)
            else:
                provider = self._activate_ollama(spec)
            self.active_model_id = spec.id
            self._last_used = self._clock()
            return provider

    def _activate_ollama(self, spec: ModelSpec) -> LLMProvider:
        if self._process is not None and self._process.is_running():
            logger.info("V3: Ollama modeline geçiliyor, llama-server durduruluyor")
            self._stop_bilge()
        installed, _ = self._ollama_snapshot()
        if installed is not None and not model_installed(installed, spec.source):
            raise ModelUnavailableError(
                detail=spec.source,
                user_message=f"{spec.label} kurulu değil. Komut istemine şunu yaz: "
                f"ollama pull {spec.source}",
            )
        self._unload_ollama_chat_models(except_source=spec.source)  # V1
        return OllamaProvider(
            spec.source,
            self.settings.ollama_host,
            num_ctx=self.settings.num_ctx,
            num_gpu=self.settings.ollama_8b_num_gpu if spec.id == LARGE_MODEL_ID else None,
        )

    def _activate_bilge(self, notify: StatusCallback) -> LLMProvider:
        reason = self._bilge_missing_reason()
        config = self._bilge_config()
        if reason or config is None:
            raise ModelUnavailableError(
                detail=reason, user_message=f"BİLGE kullanılamıyor: {reason}"
            )
        if self._process is None or not self._process.is_running():
            self._unload_ollama_chat_models()  # V2
            notify("BİLGE yükleniyor…")
            self._bilge_loading = True
            try:
                process = self._process_factory(config)
                process.start()
                process.wait_ready(timeout=self.settings.llama_server_start_timeout)
                self._process = process
            except AppError:
                self._process = None
                raise
            finally:
                self._bilge_loading = False
        return LlamaCppProvider(config.base_url)

    def _unload_ollama_chat_models(self, except_source: str | None = None) -> None:
        _, loaded = self._ollama_snapshot()
        for spec in MODELS:
            if spec.provider != "ollama" or spec.source == except_source:
                continue
            if model_installed(loaded, spec.source):
                logger.info("GPU boşaltılıyor: %s", spec.source)
                try:
                    self._ollama.generate(model=spec.source, prompt="", keep_alive=0)
                except Exception:
                    logger.exception("Model boşaltılamadı: %s", spec.source)

    def warm_up(self, model_id: str) -> bool:
        """Ollama sohbet modelini belleğe yükler (tek token üreterek; aynı `num_ctx` ile, yoksa
        ilk soruda model yeniden yüklenirdi). BİLGE ısıtılmaz: 5 GB VRAM'i kendiliğinden
        almamalı. Hata uygulamayı durdurmaz, yalnız günlüğe yazılır. Dönen değer: ısındı mı."""
        spec = self.spec(model_id)
        if spec.provider != "ollama":
            return False
        self._warming = spec.id
        try:
            provider = self.ensure_ready(model_id)
            collect(provider.stream(messages(("user", "Merhaba")), GenerationParams(max_tokens=1)))
            logger.info("Isındı: %s", spec.source)
            return True
        except AppError as exc:
            logger.warning("Isınma yapılamadı (%s): %s", spec.source, exc.user_message)
            return False
        finally:
            self._warming = None

    # ---------------------------------------------------------------- kapatma
    def _stop_bilge(self) -> None:
        if self._process is not None:
            self._process.stop()
        self._process = None
        if self.active_model_id == "bilge-9b":
            self.active_model_id = None

    def shutdown_if_idle(self) -> bool:
        """BİLGE `bilge_idle_minutes` boyunca kullanılmadıysa sunucuyu kapatır."""
        with self._lock:
            if self._process is None or not self._process.is_running():
                return False
            idle = self._clock() - (self._last_used or 0.0)
            if idle < self.settings.bilge_idle_minutes * 60:
                return False
            logger.info("BİLGE %.0f dk kullanılmadı, kapatılıyor", idle / 60)
            self._stop_bilge()
            return True

    def touch(self) -> None:
        """Üretim bitince çağrılır: boşta kalma süresi buradan sayılır."""
        self._last_used = self._clock()

    def shutdown(self) -> None:
        """Uygulama kapanırken: yalnız kendi başlattığı llama-server'ı durdurur."""
        with self._lock:
            self._stop_bilge()
