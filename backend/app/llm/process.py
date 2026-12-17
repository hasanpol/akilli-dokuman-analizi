"""llama-server sürecinin yaşam döngüsü (F3.2): başlat, hazır olmasını bekle, durdur.

Üç süreç türü var (hangisinin ne zaman çalışacağına `manager.py` karar verir):
  - BİLGE: tokenizer'ını yalnız `C:\\AI\\llama-bilge` özel derlemesi tanıyor.
  - Ministral 8B (F14.1): Ollama modelin yarısını CPU'da çalıştırıyor (8–12 token/sn); daha küçük
    nicemlenmiş GGUF burada bütünüyle GPU'ya sığıyor (~34 token/sn).
  - Yeniden sıralayıcı (F14.2): `--reranking`.
Uygulama beklenmedik biçimde kapanırsa süreçler de kapanır (`job_object.py`).
F0.6 bulguları:
  - Süreç CUDA DLL'lerini PATH'ten bulur. VS Code gibi CUDA kurulmadan önce açılmış
    programlar eski PATH'i devralır ve sunucu `0xC0000135` (DLL bulunamadı) ile çöker.
    Bu yüzden CUDA `bin` ve `bin\\x64` klasörleri PATH'in başına AÇIKÇA eklenir.
  - `/health` yüklenirken 503, hazır olunca 200 döner (~6 sn).
Sunucunun çıktısı `data/logs/llama-server.log`'a yazılır (her başlatmada baştan).
"""

import logging
import os
import socket
import subprocess
import sys
import time
from dataclasses import dataclass, replace
from pathlib import Path

import httpx

from app.core.errors import ModelStartError
from app.llm.job_object import bind_to_parent

logger = logging.getLogger(__name__)

DLL_NOT_FOUND = 0xC0000135  # Windows: STATUS_DLL_NOT_FOUND (3221225781)


def find_cuda_bin_dirs(configured: Path | None = None) -> list[Path]:
    """CUDA'nın DLL klasörleri: ayardan, yoksa CUDA_PATH'ten (süreç ortamı ya da makine
    ortamı/kayıt defteri; devralınan ortam eski olabilir)."""
    roots: list[Path] = []
    if configured is not None:
        roots.append(configured.parent if configured.name.lower() == "bin" else configured)
    cuda_path = os.environ.get("CUDA_PATH") or _machine_env("CUDA_PATH")
    if cuda_path:
        roots.append(Path(cuda_path))
    dirs: list[Path] = []
    for root in roots:
        for candidate in (root / "bin", root / "bin" / "x64"):
            if candidate.is_dir() and candidate not in dirs:
                dirs.append(candidate)
    return dirs


def _machine_env(name: str) -> str | None:
    if sys.platform != "win32":
        return None
    import winreg

    key_path = r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path) as key:
            value, _ = winreg.QueryValueEx(key, name)
            return str(value)
    except OSError:
        return None


@dataclass(frozen=True)
class LlamaServerConfig:
    executable: Path
    model_path: Path
    port: int = 8081
    ctx: int = 4096
    gpu_layers: int = 99
    parallel: int = 1
    extra: tuple[str, ...] = ()  # modele özgü ek bayraklar
    log_path: Path | None = None
    cuda_bin_dirs: tuple[Path, ...] = ()

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def command(self) -> list[str]:
        return [
            str(self.executable),
            "-m", str(self.model_path),
            "--host", "127.0.0.1",
            "--port", str(self.port),
            "-c", str(self.ctx),
            "-np", str(self.parallel),
            "-ngl", str(self.gpu_layers),
            "-fa", "on",
            "--no-webui",
            *self.extra,
        ]  # fmt: skip

    def environment(self) -> dict[str, str]:
        env = dict(os.environ)
        extra = os.pathsep.join(str(d) for d in self.cuda_bin_dirs)
        env["PATH"] = f"{extra}{os.pathsep}{env.get('PATH', '')}" if extra else env.get("PATH", "")
        return env


def health(base_url: str, timeout: float = 2.0) -> int | None:
    """`/health` durum kodu (200 hazır, 503 yükleniyor); sunucu yoksa None."""
    try:
        return httpx.get(f"{base_url}/health", timeout=timeout).status_code
    except httpx.HTTPError:
        return None


def port_in_use(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(0.2)
        return probe.connect_ex(("127.0.0.1", port)) == 0


def with_free_port(config: LlamaServerConfig, tries: int = 5) -> LlamaServerConfig:
    """Port doluysa (ör. uygulamanın ikinci bir kopyası açık) 10 sonrakini dener."""
    for step in range(tries):
        port = config.port + 10 * step
        if not port_in_use(port):
            return replace(config, port=port)
    return config  # hepsi dolu: start() açıklayıcı hatayı verir


class LlamaServerProcess:
    def __init__(self, config: LlamaServerConfig) -> None:
        self.config = config
        self._process: subprocess.Popen[bytes] | None = None
        self._log_file: object | None = None

    @property
    def pid(self) -> int | None:
        return self._process.pid if self._process else None

    def is_running(self) -> bool:
        return self._process is not None and self._process.poll() is None

    def start(self) -> None:
        """Süreci başlatır (beklemez). Zaten çalışıyorsa bir şey yapmaz."""
        if self.is_running():
            return
        cfg = self.config
        for path, label in ((cfg.executable, "llama-server.exe"), (cfg.model_path, "GGUF")):
            if not path.is_file():
                raise ModelStartError(detail=f"{label} bulunamadı: {path}")
        if health(cfg.base_url) is not None:
            raise ModelStartError(
                detail=f"{cfg.port} portunda zaten bir sunucu çalışıyor; başka bir port seç "
                "(ADA_LLAMA_SERVER_PORT) ya da o süreci kapat."
            )
        log = subprocess.DEVNULL
        if cfg.log_path is not None:
            cfg.log_path.parent.mkdir(parents=True, exist_ok=True)
            log_file = cfg.log_path.open("wb")
            self._log_file = log_file
            log = log_file  # type: ignore[assignment]
        flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        logger.info("llama-server başlatılıyor: %s", " ".join(cfg.command()))
        self._process = subprocess.Popen(
            cfg.command(),
            env=cfg.environment(),
            stdout=log,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            creationflags=flags,
        )
        bind_to_parent(self._process)

    def wait_ready(self, timeout: float = 120.0, interval: float = 0.25) -> float:
        """`/health` 200 olana kadar bekler; geçen süreyi (sn) döner. Süreç ölürse hata."""
        started = time.perf_counter()
        while time.perf_counter() - started < timeout:
            if self._process is None:
                raise ModelStartError(detail="Süreç başlatılmadı.")
            code = self._process.poll()
            if code is not None:
                self._close_log()
                raise ModelStartError(detail=self._crash_detail(code))
            if health(self.config.base_url, timeout=1.0) == 200:
                elapsed = time.perf_counter() - started
                logger.info("llama-server hazır (%.1f sn, pid %s)", elapsed, self.pid)
                return elapsed
            time.sleep(interval)
        self.stop()
        raise ModelStartError(detail=f"{timeout:.0f} sn içinde hazır olmadı.")

    def stop(self, timeout: float = 10.0) -> None:
        """Yalnız kendi başlattığı süreci kapatır."""
        process = self._process
        if process is not None and process.poll() is None:
            logger.info("llama-server durduruluyor (pid %s)", process.pid)
            process.terminate()
            try:
                process.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=timeout)
        self._process = None
        self._close_log()

    def _close_log(self) -> None:
        close = getattr(self._log_file, "close", None)
        if close is not None:
            close()
        self._log_file = None

    def _crash_detail(self, code: int) -> str:
        unsigned = code & 0xFFFFFFFF
        detail = f"llama-server çıkış kodu {code} (0x{unsigned:08X})."
        if unsigned == DLL_NOT_FOUND:
            detail += (
                " CUDA DLL'leri bulunamadı: ADA_CUDA_BIN_DIR'i ayarla ya da CUDA_PATH'i kontrol et."
            )
        log_path = self.config.log_path
        if log_path is not None and log_path.is_file():
            tail = log_path.read_text(encoding="utf-8", errors="replace").splitlines()[-15:]
            detail += " Günlüğün sonu:\n" + "\n".join(tail)
        return detail
