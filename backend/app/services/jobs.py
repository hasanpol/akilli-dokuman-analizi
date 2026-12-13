"""Arka plan yükleme kuyruğu (F4.3): dokümanlar sırayla, tek işçiyle işlenir.

Neden kuyruk? 112 sayfalık bir PDF ~15 sn sürer. HTTP isteği bu kadar beklemesin: yükleme
ucu dosyayı alır, bir "iş" açar ve hemen döner (202). İşçi iş parçacığı işleri geldiği
sırayla tek tek işler; arayüz ilerlemeyi GET /api/jobs/{id}/events akışından izler.

Neden tek işçi? Embedding Ollama'da, GPU'da çalışıyor; aynı anda iki PDF işlemek hızlandırmaz,
belleği zorlar ve ilerleme sırasını karıştırır.

İş durumu SQLite'ta (ingestion_jobs) tutulur. Yüklenen dosyanın baytları yalnız bellekte
durur; uygulama kapanırsa sıradaki işler açılışta "yarım kaldı" olarak işaretlenir ve
kullanıcı dosyayı yeniden yükler.
"""

import logging
import queue
import threading
from collections.abc import Callable
from dataclasses import dataclass

from app.core.errors import AppError
from app.rag.ingestion import fingerprint
from app.services.ingestion import IngestionService
from app.storage.repositories.jobs import JobInfo, JobRepository

logger = logging.getLogger(__name__)

INTERRUPTED_CODE = "JOB_INTERRUPTED"
INTERRUPTED_MESSAGE = "Uygulama kapandığı için yükleme yarım kaldı. Dosyayı yeniden yükle."


@dataclass(frozen=True)
class _Task:
    job_id: str
    data: bytes
    filename: str


class IngestionQueue:
    def __init__(
        self,
        ingestion: IngestionService,
        jobs: JobRepository,
        on_ready: Callable[[str], object] | None = None,
    ) -> None:
        self.ingestion = ingestion
        self.jobs = jobs
        # Doküman hazır olunca çağrılır (F11.5: önden analizi sıraya koyar).
        self.on_ready = on_ready
        self._tasks: queue.Queue[_Task | None] = queue.Queue()
        self._worker: threading.Thread | None = None

    # ---------------------------------------------------------------- yaşam döngüsü
    def start(self) -> None:
        interrupted = self.jobs.fail_unfinished(INTERRUPTED_MESSAGE, INTERRUPTED_CODE)
        if interrupted:
            logger.warning("Önceki çalışmadan %d yükleme işi yarım kalmış", interrupted)
        self._worker = threading.Thread(target=self._run, name="ingestion-worker", daemon=True)
        self._worker.start()

    def stop(self, timeout: float = 10.0) -> None:
        """Sıradaki işi bitirip durur. Süre aşılırsa işçi bırakılır; yarım doküman bir sonraki
        açılışta temizlenir (recover_incomplete)."""
        if self._worker is None:
            return
        self._tasks.put(None)
        self._worker.join(timeout)
        self._worker = None

    # ---------------------------------------------------------------- iş ekleme
    def submit(self, data: bytes, filename: str) -> JobInfo:
        """İşi sıraya koyar. Doküman kimliği (parmak izi) hemen hesaplanır."""
        job = self.jobs.create(filename, fingerprint(data))
        self._tasks.put(_Task(job.id, data, filename))
        return job

    def reject(self, filename: str, error: AppError) -> JobInfo:
        """İşlenmeden reddedilen dosya (ör. PDF değil) için başarısız bir iş kaydı açar.
        Çoklu yüklemede her dosyanın bir sonucu olsun, diğerleri durmasın diye."""
        job = self.jobs.create(
            filename, status="failed", message=error.user_message, error_code=error.code
        )
        self.jobs.update(job.id, status="failed")  # finished_at
        return self.jobs.get(job.id)

    # ---------------------------------------------------------------- işçi
    def _run(self) -> None:
        while True:
            task = self._tasks.get()
            if task is None:
                return
            self._process(task)

    def _process(self, task: _Task) -> None:
        self.jobs.update(task.job_id, status="running", message="Dosya okunuyor")

        def progress(ratio: float, message: str) -> None:
            self.jobs.update(task.job_id, progress=round(ratio, 4), message=message)

        try:
            info = self.ingestion.ingest(task.data, task.filename, progress)
        except AppError as exc:
            logger.info("Yükleme başarısız: %s (%s)", task.filename, exc.code)
            self.jobs.update(
                task.job_id, status="failed", message=exc.user_message, error_code=exc.code
            )
        except Exception:
            logger.exception("Yükleme beklenmeyen hatayla bitti: %s", task.filename)
            error = AppError()
            self.jobs.update(
                task.job_id, status="failed", message=error.user_message, error_code=error.code
            )
        else:
            self.jobs.update(
                task.job_id, status="done", progress=1.0, message="Hazır", document_id=info.id
            )
            if self.on_ready is not None:
                try:
                    self.on_ready(info.id)
                except Exception:
                    logger.exception("Yükleme sonrası iş başarısız: %s", info.id)
