"""Önden analiz (F11.5): yüklenen dokümanın analizi, kullanıcı istemeden arka planda hazırlanır.

Neden? 112 sayfalık bir dokümanın analizi dakikalar sürer (F10.6: 291 sn). Kullanıcı "bu
dokümanı özetle" dediğinde ya da Analiz sekmesini açtığında beklemesin: kısa dokümanların
(varsayılan ≤ 30 sayfa) analizi yükleme biter bitmez sıraya girer ve boş zamanda yazılır.

Kurallar:
  - Sohbet her zaman önce gelir. Bir soru ya da kullanıcının başlattığı analiz geldiğinde
    (`interactive()`), süren önden analiz hemen durdurulur (model akışı iptal edilir). Kullanıcı
    işi bitip `QUIET_SECONDS` geçince kaldığı yerden sürer: bitmiş bölümlerin notları
    `AnalysisService`'in belleğinde durur, yeniden üretilmez.
  - BİLGE etkinse çalışmaz: analiz sohbet modeliyle yapılır, 3B'yi yüklemek BİLGE'yi GPU'dan
    atar. Kullanıcı Ollama modeline dönünce sıradaki iş sürer.
  - Sırada en çok `analysis_prefetch_max_queue` doküman bekler; toplu yüklemede kalanların
    analizi kullanıcı istediğinde yapılır (F14).
  - Rapor zaten varsa (herhangi bir sohbet modeliyle) yeniden yazılmaz.
  - Uygulama kapanınca yarım iş kaybolur; açılışta analizi olmayan kısa dokümanlar yeniden
    sıraya girer.
"""

import contextlib
import logging
import threading
import time
from collections import deque
from collections.abc import Callable, Iterator
from typing import Literal, Protocol

from app.core.config import Settings
from app.llm.registry import BY_ID
from app.services.analysis import AnalysisDone, AnalysisError, AnalysisService
from app.services.ingestion import IngestionService

logger = logging.getLogger(__name__)

AnalysisState = Literal["none", "queued", "running", "ready"]
QUIET_SECONDS = 3.0  # kullanıcı işi bittikten sonra bu kadar sessizlik beklenir


class ActiveModel(Protocol):
    active_model_id: str | None


class AnalysisPrefetcher:
    def __init__(
        self,
        settings: Settings,
        ingestion: IngestionService,
        analysis: AnalysisService,
        models: object,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.settings = settings
        self.ingestion = ingestion
        self.analysis = analysis
        self.models = models
        self.clock = clock
        self._queue: deque[str] = deque()
        self._lock = threading.Condition()
        self._busy = 0  # süren kullanıcı işi (soru, analiz) sayısı
        self._last_busy = 0.0
        self._current: str | None = None
        self._cancel = threading.Event()
        self._stopped = False
        self._worker: threading.Thread | None = None

    @property
    def enabled(self) -> bool:
        return self.settings.analysis_prefetch

    # ---------------------------------------------------------------- yaşam döngüsü
    def start(self) -> None:
        if not self.enabled or self._worker is not None:
            return
        self._stopped = False
        self._worker = threading.Thread(target=self._run, name="analysis-prefetch", daemon=True)
        self._worker.start()
        for info in sorted(self.ingestion.list_documents(), key=lambda d: d.created_at):
            self.schedule(info.id)

    def stop(self, timeout: float = 5.0) -> None:
        with self._lock:
            self._stopped = True
            self._cancel.set()
            self._lock.notify_all()
        if self._worker is not None:
            self._worker.join(timeout)
            self._worker = None

    # ---------------------------------------------------------------- dış arayüz
    def schedule(self, document_id: str) -> bool:
        """Doküman uygunsa sıraya koyar. Dönen değer: sıraya girdi mi."""
        if not self.enabled:
            return False
        try:
            info = self.ingestion.get(document_id)
        except Exception:
            return False
        if info.page_count > self.settings.analysis_prefetch_max_pages:
            return False
        if self.analysis.analyses.get(document_id) is not None:
            return False
        with self._lock:
            if document_id in self._queue or document_id == self._current:
                return False
            if len(self._queue) >= self.settings.analysis_prefetch_max_queue:
                return False
            self._queue.append(document_id)
            self._lock.notify_all()
        return True

    def forget(self, document_id: str) -> None:
        """Doküman silindi: sıradan çıkar, işleniyorsa durdur."""
        with self._lock:
            with contextlib.suppress(ValueError):
                self._queue.remove(document_id)
            if self._current == document_id:
                self._cancel.set()

    def state(self, document_id: str) -> AnalysisState:
        if self.analysis.analyses.get(document_id) is not None:
            return "ready"
        with self._lock:
            if self._current == document_id:
                return "running"
            if document_id in self._queue:
                return "queued"
        return "none"

    @contextlib.contextmanager
    def interactive(self) -> Iterator[None]:
        """Kullanıcı işi süresince önden analiz durur (sohbet ve elle analiz bunu sarar)."""
        with self._lock:
            self._busy += 1
            self._cancel.set()  # süren önden analiz hemen bıraksın
            self._lock.notify_all()
        try:
            yield
        finally:
            with self._lock:
                self._busy -= 1
                self._last_busy = self.clock()
                self._lock.notify_all()

    # ---------------------------------------------------------------- işçi
    def _bilge_active(self) -> bool:
        return getattr(self.models, "active_model_id", None) == "bilge-9b"

    def _can_run(self) -> bool:
        return (
            self._busy == 0
            and self.clock() - self._last_busy >= QUIET_SECONDS
            and not self._bilge_active()
        )

    def _next(self) -> str | None:
        """Çalışma sırası gelen dokümanı verir; durdurulursa None."""
        with self._lock:
            while not self._stopped:
                if self._queue and self._can_run():
                    self._current = self._queue.popleft()
                    self._cancel = threading.Event()
                    return self._current
                self._lock.wait(timeout=0.5)
            return None

    def _run(self) -> None:
        while (document_id := self._next()) is not None:
            interrupted = False
            try:
                interrupted = self._analyze(document_id)
            except Exception:
                logger.exception("Önden analiz başarısız: %s", document_id)
            finally:
                with self._lock:
                    self._current = None
                    if interrupted and not self._stopped:
                        self._queue.appendleft(document_id)  # kaldığı yerden sürsün

    def _model(self) -> str:
        """Kullanıcının şu an kullandığı sohbet modeli; yoksa varsayılan. Her zaman varsayılanla
        çalışmak, başka modelle sohbet edilirken GPU'daki modeli boşaltıp yenisini yükletiyordu."""
        active = getattr(self.models, "active_model_id", None)
        if active in BY_ID and BY_ID[active].family == "chat":
            return str(active)
        return self.settings.default_model

    def _analyze(self, document_id: str) -> bool:
        """Analizi yürütür. Dönen değer: kullanıcı işi yüzünden yarıda kaldı mı."""
        started = self.clock()
        model = self._model()
        cancel = self._cancel
        for event in self.analysis.analyze(document_id, model, cancel=cancel):
            if isinstance(event, AnalysisDone):
                logger.info("Önden analiz hazır: %s (%.1f sn)", document_id, self.clock() - started)
                return False
            if isinstance(event, AnalysisError):
                logger.warning("Önden analiz yapılamadı: %s (%s)", document_id, event.code)
                return False
        return cancel.is_set() and not self._stopped and self._still_exists(document_id)

    def _still_exists(self, document_id: str) -> bool:
        try:
            self.ingestion.get(document_id)
            return True
        except Exception:
            return False
