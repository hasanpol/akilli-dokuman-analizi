"""Model yöneticisi (F3.3): hangi model hazır, model değişince GPU belleği nasıl yönetilir.

İki model llama-server'da çalışır: BİLGE ve (GGUF dosyası `.env`'de tanımlıysa, F14.1)
Ministral 8B. Dosya yoksa 8B Ollama'ya döner: aynı cevaplar, yaklaşık üç kat yavaş.

VRAM politikası (PLAN §4.4, RTX 4050 6 GB):
  V1. GPU'da aynı anda en fazla BİR üretim modeli: Ollama modelleri arasında geçerken
      diğeri boşaltılır.
  V2. llama-server modeli seçilince Ollama sohbet modelleri boşaltılır, sonra sunucu başlatılır
      ve `/health` hazır diyene kadar beklenir ("… yükleniyor" durumu bildirilir).
  V3. Başka modele geçilince llama-server durdurulur.
  V4. Embedding modeli CPU'da çalışır (F14.1: soru başına ~40 ms; GPU'da 8B'ye yer kalmıyordu).
      Yönetici ona dokunmaz.
  V5. Yeniden sıralayıcı (~420 MB, F14.2) sohbet modelinin yanında durur; BİLGE'nin yanına
      sığmadığı için o seçilince kapatılır. Açılamazsa arama sıralayıcısız sürer.
  V6. Süren bir cevap bitmeden başka modele geçilmez: yeni istek bekler, süren işin sonraki
      parçası da sırasını ona bırakır (`ManagedProvider`).
Sunucular bir süre kullanılmazsa `shutdown_if_idle()` hepsini kapatır; sonraki soru açar.
"""

import contextlib
import logging
import threading
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, Protocol

import ollama

from app.core.config import LARGE_MODEL_ID, Settings
from app.core.errors import AppError, ModelUnavailableError
from app.llm.base import (
    GenerationParams,
    LLMProvider,
    Prompt,
    StreamEvent,
    collect,
    messages,
)
from app.llm.llamacpp_provider import LlamaCppProvider
from app.llm.ollama_provider import OllamaProvider, model_installed
from app.llm.process import (
    LlamaServerConfig,
    LlamaServerProcess,
    find_cuda_bin_dirs,
    with_free_port,
)
from app.llm.registry import BY_ID, MODELS, ModelSpec

logger = logging.getLogger(__name__)

ModelState = Literal["ready", "loading", "offline", "missing"]
StatusCallback = Callable[[str], None]

BILGE_ID = "bilge-9b"
# 8B: sohbet şablonu sunucuda, önbellek 8 bit (yarı bellek), istem büyük paketlerle okunur.
_LARGE_FLAGS = ("-b", "2048", "-ub", "512", "-ctk", "q8_0", "-ctv", "q8_0", "--jinja")
_RERANKER_FLAGS = ("--reranking", "-b", "1024", "-ub", "1024")
_RERANKER_CTX = 2048  # iki paralel istek, her biri 1024 token
RESERVE_SECONDS = 10.0  # hazırlanan model, ilk sorusu gelene kadar en çok bu kadar bekletilir
_LABELS = {BILGE_ID: "BİLGE", LARGE_MODEL_ID: "Ministral 8B"}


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


class ManagedProvider:
    """Yöneticinin verdiği sağlayıcı. Her üretimde modelin hâlâ hazır olduğuna bakar (araya başka
    model girdiyse yeniden yükletir) ve üretim sürerken modelin kapatılmasını engeller."""

    def __init__(self, manager: "ModelManager", model_id: str, inner: LLMProvider) -> None:
        self._manager = manager
        self._model_id = model_id
        self.inner = inner

    @property
    def name(self) -> str:
        return self.inner.name

    def stream(
        self,
        prompt: Prompt,
        params: GenerationParams,
        cancel: threading.Event | None = None,
    ) -> Iterator[StreamEvent]:
        with self._manager.in_use(self._model_id) as inner:
            self.inner = inner
            yield from inner.stream(prompt, params, cancel)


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
        self._freed = threading.Condition(self._lock)  # bir üretim bitince haber verir
        self._streams = 0  # süren üretim sayısı (hepsi active_model_id ile)
        self._reserved: tuple[str, float] | None = None  # (sırası gelen model, son an)
        self._provider: LLMProvider | None = None  # active_model_id'nin sağlayıcısı
        self._process: ServerProcess | None = None  # üretim modelinin sunucusu
        self._server_model: str | None = None  # o sunucudaki model
        self._server_url = ""
        self._loading: str | None = None  # şu an yüklenen sunucu modeli
        self._reranker: ServerProcess | None = None
        self._reranker_url = ""
        self._reranker_failed = False
        self._large_failed = False  # 8B sunucusu açılamadı: bu oturumda Ollama'dan çalışır
        self._warming: str | None = None  # F11.2: açılışta ısınan model
        self._last_used: float | None = None
        self.active_model_id: str | None = None

    # ---------------------------------------------------------------- uygunluk
    def spec(self, model_id: str) -> ModelSpec:
        if model_id not in BY_ID:
            raise ModelUnavailableError(detail=f"Bilinmeyen model: {model_id}")
        return BY_ID[model_id]

    def _model_path(self, model_id: str) -> Path | None:
        s = self.settings
        return s.bilge_model_path if model_id == BILGE_ID else s.ministral_8b_model_path

    def _server_config(self, model_id: str) -> LlamaServerConfig | None:
        """Modelin llama-server ayarı; yolları tanımlı değilse None."""
        s = self.settings
        path = self._model_path(model_id)
        if path is None or s.llama_server_path is None:
            return None
        bilge = model_id == BILGE_ID
        return LlamaServerConfig(
            executable=s.llama_server_path,
            model_path=path,
            port=s.llama_server_port,
            ctx=s.llama_server_ctx if bilge else s.num_ctx,
            gpu_layers=s.llama_server_gpu_layers,
            log_path=s.logs_dir / "llama-server.log",
            cuda_bin_dirs=tuple(find_cuda_bin_dirs(s.cuda_bin_dir)),
            extra=() if bilge else _LARGE_FLAGS,
        )

    def _missing_reason(self, model_id: str) -> str:
        """Model llama-server'da neden çalışamaz? Boş metin: çalışabilir."""
        config = self._server_config(model_id)
        if config is None:
            name = "ADA_BILGE_MODEL_PATH" if model_id == BILGE_ID else "ADA_MINISTRAL_8B_MODEL_PATH"
            return f".env'de {name} ve ADA_LLAMA_SERVER_PATH tanımlı değil."
        for path, label in ((config.model_path, "GGUF"), (config.executable, "llama-server")):
            if not path.is_file():
                return f"{label} dosyası bulunamadı: {path}"
        return ""

    def uses_server(self, model_id: str) -> bool:
        """Bu model llama-server'da mı çalışır? (8B: dosyası varsa; BİLGE: her zaman)"""
        if model_id == LARGE_MODEL_ID:
            return not self._large_failed and not self._missing_reason(model_id)
        return model_id == BILGE_ID

    def _server_running(self, model_id: str) -> bool:
        return (
            self._server_model == model_id
            and self._process is not None
            and self._process.is_running()
        )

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
            if self.uses_server(spec.id):
                reason = self._missing_reason(spec.id)
                running = self._server_running(spec.id)
                if reason:
                    state: ModelState = "missing"
                    detail = reason
                elif self._loading == spec.id or self._warming == spec.id:
                    state, detail = "loading", f"{_LABELS[spec.id]} yükleniyor…"
                else:
                    state, detail = "ready", "" if running else "Seçilince yüklenir (~6 sn)."
                is_loaded = running and self._loading is None
            else:
                if installed is None:
                    state, detail = "offline", "Ollama çalışmıyor."
                elif not model_installed(installed, spec.source):
                    state, detail = "missing", f"Kurmak için: ollama pull {spec.source}"
                elif self._warming == spec.id:
                    state, detail = "loading", "Isınıyor…"
                else:
                    state, detail = "ready", ""
                is_loaded = model_installed(loaded, spec.source)
            result.append(
                ModelStatus(spec.id, spec.label, spec.family, state, is_loaded, detail, spec.note)
            )
        return result

    # ---------------------------------------------------------------- etkinleştirme
    def ensure_ready(
        self, model_id: str, on_status: StatusCallback | None = None
    ) -> ManagedProvider:
        """Modeli kullanıma hazırlar (VRAM politikasıyla) ve sağlayıcısını döner. Başka modelin
        süren cevabı varsa bitmesini bekler."""
        spec = self.spec(model_id)
        notify = on_status or (lambda _message: None)
        with self._lock:
            if self._other_streaming(spec.id):
                notify("Süren cevabın bitmesi bekleniyor…")
                while self._other_streaming(spec.id):
                    self._reserve(spec.id)
                    self._freed.wait(timeout=1.0)
            inner = self._activate(spec, notify)
            self._reserve(spec.id)
            return ManagedProvider(self, spec.id, inner)

    @contextlib.contextmanager
    def in_use(self, model_id: str) -> Iterator[LLMProvider]:
        """Üretim süresince modeli elde tutar."""
        spec = self.spec(model_id)
        with self._lock:
            while self._other_streaming(spec.id) or self._reserved_for_other(spec.id):
                self._freed.wait(timeout=0.25)
            inner = self._provider
            if inner is None or self.active_model_id != spec.id or not self._alive(spec.id):
                inner = self._activate(spec, lambda _message: None)
            self._reserved = None
            self._streams += 1
        try:
            yield inner
        finally:
            with self._lock:
                self._streams -= 1
                self._last_used = self._clock()
                self._freed.notify_all()

    def _other_streaming(self, model_id: str) -> bool:
        return self._streams > 0 and self.active_model_id not in (None, model_id)

    def _reserve(self, model_id: str) -> None:
        self._reserved = (model_id, time.monotonic() + RESERVE_SECONDS)

    def _reserved_for_other(self, model_id: str) -> bool:
        if self._reserved is None:
            return False
        owner, deadline = self._reserved
        return owner != model_id and time.monotonic() < deadline

    def _alive(self, model_id: str) -> bool:
        return not self.uses_server(model_id) or self._server_running(model_id)

    def _activate(self, spec: ModelSpec, notify: StatusCallback) -> LLMProvider:
        with self._lock:
            provider: LLMProvider | None = None
            if self.uses_server(spec.id):
                provider = self._activate_server_or_fall_back(spec, notify)
            if provider is None:
                provider = self._activate_ollama(spec)
            self.ensure_reranker(spec.id)
            self.active_model_id = spec.id
            self._provider = provider
            self._last_used = self._clock()
            return provider

    def _activate_server_or_fall_back(
        self, spec: ModelSpec, notify: StatusCallback
    ) -> LLMProvider | None:
        """Sunucudaki model; 8B açılamaz (ör. GPU belleği başka programda) ama Ollama'da
        kuruluysa None döner ve oradan çalışır: yavaş cevap, hiç cevap vermemekten iyidir."""
        try:
            return self._activate_server(spec, notify)
        except AppError as exc:
            installed, _ = self._ollama_snapshot()
            if spec.id != LARGE_MODEL_ID or not model_installed(installed or set(), spec.source):
                raise
            logger.warning("8B sunucusu açılamadı, Ollama'ya dönülüyor: %s", exc.detail)
            self._large_failed = True
            notify("Ministral 8B yedek kipte açılıyor (daha yavaş)…")
            return None

    def _activate_ollama(self, spec: ModelSpec) -> LLMProvider:
        if self._process is not None and self._process.is_running():
            logger.info("V3: Ollama modeline geçiliyor, llama-server durduruluyor")
            self._stop_server()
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

    def _activate_server(self, spec: ModelSpec, notify: StatusCallback) -> LLMProvider:
        label = _LABELS[spec.id]
        reason = self._missing_reason(spec.id)
        config = self._server_config(spec.id)
        if reason or config is None:
            raise ModelUnavailableError(
                detail=reason, user_message=f"{label} kullanılamıyor: {reason}"
            )
        if not self._server_running(spec.id):
            if self._process is not None:
                self._stop_server()  # V3: sunucuda başka model var ya da süreç ölmüş
            if spec.id == BILGE_ID:
                self._stop_reranker()  # V5
            self._unload_ollama_chat_models()  # V2
            notify(f"{label} yükleniyor…")
            self._loading = spec.id
            try:
                config = with_free_port(config)
                process = self._process_factory(config)
                process.start()
                process.wait_ready(timeout=self.settings.llama_server_start_timeout)
                self._process = process
                self._server_model = spec.id
                self._server_url = config.base_url
            except AppError:
                self._process = None
                self._server_model = None
                raise
            finally:
                self._loading = None
        return LlamaCppProvider(
            self._server_url,
            label=spec.id,
            default_max_tokens=160 if spec.id == BILGE_ID else self.settings.answer_max_tokens,
            display_name=label,
        )

    # ---------------------------------------------------------------- yeniden sıralayıcı (F14.2)
    def _reranker_config(self) -> LlamaServerConfig | None:
        s = self.settings
        if s.retriever != "rerank" or s.reranker_model_path is None or s.llama_server_path is None:
            return None
        if not s.reranker_model_path.is_file() or not s.llama_server_path.is_file():
            return None
        return LlamaServerConfig(
            executable=s.llama_server_path,
            model_path=s.reranker_model_path,
            port=s.reranker_port,
            ctx=_RERANKER_CTX,
            parallel=2,
            log_path=s.logs_dir / "reranker.log",
            cuda_bin_dirs=tuple(find_cuda_bin_dirs(s.cuda_bin_dir)),
            extra=_RERANKER_FLAGS,
        )

    def ensure_reranker(self, model_id: str) -> None:
        """Sıralayıcıyı (yoksa) başlatır. Başlamazsa bu oturumda yeniden denenmez: arama onsuz
        da çalışır, her soruda birkaç saniye beklemek daha kötü olur."""
        if model_id == BILGE_ID or self._reranker_failed:
            return
        if self._reranker is not None and self._reranker.is_running():
            return
        config = self._reranker_config()
        if config is None:
            return
        try:
            config = with_free_port(config)
            process = self._process_factory(config)
            process.start()
            process.wait_ready(timeout=30.0)
            self._reranker, self._reranker_url = process, config.base_url
        except AppError as exc:
            self._reranker, self._reranker_failed = None, True
            logger.warning("Yeniden sıralayıcı başlatılamadı, arama onsuz sürer: %s", exc.detail)

    def reranker_url(self) -> str | None:
        """Çalışan sıralayıcının adresi; çalışmıyorsa None (arama onsuz yapılır)."""
        running = self._reranker is not None and self._reranker.is_running()
        return self._reranker_url if running else None

    def _stop_reranker(self) -> None:
        if self._reranker is not None:
            self._reranker.stop()
        self._reranker = None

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

    def warm_up(self, model_id: str, prompt: Prompt | None = None) -> bool:
        """Sohbet modelini belleğe yükler ve tek token ürettirir. `prompt`: gerçek istemin
        değişmeyen başı (talimat ve örnekler); llama-server onu önbelleğe alır, ilk soruda
        yeniden okumaz. BİLGE ısıtılmaz: 5 GB VRAM'i kendiliğinden almamalı. Hata uygulamayı
        durdurmaz, yalnız günlüğe yazılır. Dönen değer: ısındı mı."""
        spec = self.spec(model_id)
        if spec.id == BILGE_ID:
            return False
        self._warming = spec.id
        try:
            provider = self.ensure_ready(model_id)
            first = prompt if prompt is not None else messages(("user", "Merhaba"))
            collect(provider.stream(first, GenerationParams(max_tokens=1)))
            logger.info("Isındı: %s", spec.id)
            return True
        except AppError as exc:
            logger.warning("Isınma yapılamadı (%s): %s", spec.source, exc.user_message)
            return False
        finally:
            self._warming = None

    # ---------------------------------------------------------------- kapatma
    def _stop_server(self) -> None:
        if self._process is not None:
            self._process.stop()
        if self.active_model_id == self._server_model:
            self.active_model_id = None
        self._process = None
        self._server_model = None

    def shutdown_if_idle(self) -> bool:
        """Sunucular uzun süre kullanılmadıysa kapatır, VRAM boşalır (BİLGE 15 dk, 8B 60 dk)."""
        with self._lock:
            server = self._process is not None and self._process.is_running()
            if self._streams or (not server and self.reranker_url() is None):
                return False
            idle = self._clock() - (self._last_used or 0.0)
            s = self.settings
            limit = s.bilge_idle_minutes if self._server_model == BILGE_ID else s.large_idle_minutes
            if idle < limit * 60:
                return False
            logger.info("Sunucular %.0f dk kullanılmadı, kapatılıyor", idle / 60)
            self._stop_server()
            self._stop_reranker()
            return True

    def touch(self) -> None:
        """Üretim bitince çağrılır: boşta kalma süresi buradan sayılır."""
        self._last_used = self._clock()

    def shutdown(self) -> None:
        """Uygulama kapanırken: yalnız kendi başlattığı sunucuları durdurur."""
        with self._lock:
            self._stop_server()
            self._stop_reranker()
