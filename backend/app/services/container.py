"""Servis kabı (F4.1): uygulamanın bütün servisleri tek yerde, tek veritabanı motoruyla.

API açılırken `build_services()` bir kez çağrılır, kapanırken `Services.close()`.
Her istek aynı nesneleri kullanır (FastAPI bağımlılığı: `app/api/deps.py`).

Neden tek motor? Faz 3'e kadar her servis kendi SQLite motorunu kuruyordu ve kimse
kapatmıyordu (testlerde ResourceWarning). Uygulamada motor bir tane olmalı ve kapanışta
bırakılmalı.
"""

import logging
import threading
import time
from dataclasses import dataclass
from typing import Protocol

from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.core.errors import AppError
from app.llm.base import Prompt
from app.llm.manager import ModelManager, ModelStatus
from app.rag.embedding import Embedder
from app.rag.ingestion.formats.ocr import OcrEngine, prewarm_pool
from app.rag.prompting import get_template, warmup_prompt
from app.rag.retrieval import LlamaReranker, build_retriever
from app.services.analysis import AnalysisService
from app.services.chat import ChatService, ModelProvider
from app.services.ingestion import IngestionService, build_ingestion_service
from app.services.jobs import IngestionQueue
from app.services.prefetch import AnalysisPrefetcher
from app.services.search import SearchService
from app.services.tables import TableQuestions
from app.storage.db import create_db_engine, init_db, make_session_factory
from app.storage.repositories.analyses import AnalysisRepository
from app.storage.repositories.conversations import ConversationRepository
from app.storage.repositories.jobs import JobRepository

logger = logging.getLogger(__name__)


class ModelControl(ModelProvider, Protocol):
    """API'nin model yöneticisinden beklediği (ModelManager bunu sağlar; testlerde sahtesi)."""

    def statuses(self) -> list[ModelStatus]: ...
    def touch(self) -> None: ...
    def shutdown_if_idle(self) -> bool: ...
    def shutdown(self) -> None: ...
    def warm_up(self, model_id: str, prompt: Prompt | None = None) -> bool: ...
    def reranker_url(self) -> str | None: ...


@dataclass
class Services:
    settings: Settings
    engine: Engine
    sessions: sessionmaker[Session]
    ingestion: IngestionService
    conversations: ConversationRepository
    models: ModelControl
    chat: ChatService
    analysis: AnalysisService
    search: SearchService
    jobs: IngestionQueue
    prefetch: AnalysisPrefetcher

    def start(self) -> None:
        """Açılış işleri: yarım kalan dokümanları temizle, yükleme kuyruğunu başlat."""
        cleaned = self.ingestion.recover_incomplete()
        if cleaned:
            logger.warning("Açılışta %d yarım doküman temizlendi", cleaned)
        if not self.ingestion.index_is_current():
            logger.warning(
                "Kütüphane eski ayarlarla indekslenmiş. Çalıştır: python -m app.cli reindex"
            )
        self.jobs.start()
        self.prefetch.start()
        if self.settings.warmup_on_start:
            threading.Thread(target=self.warm_up, name="warm-up", daemon=True).start()

    def warm_up(self) -> None:
        """F11.2: embedding modelini ve varsayılan sohbet modelini belleğe yükler. Ollama
        kapalıysa sessizce vazgeçer; kullanıcı ilk soruda zaten açıklayıcı hata görür."""
        started = time.perf_counter()
        try:
            self.ingestion.embedder.embed_query("ısınma")
        except AppError as exc:
            logger.warning("Embedding ısınması yapılamadı: %s", exc.user_message)
            return
        model = self.settings.default_model
        template = get_template(self.settings.prompt_chat_for(model))
        self.models.warm_up(model, warmup_prompt(template))
        if OcrEngine(self.settings.tessdata_dir, self.settings.ocr_languages).available:
            try:
                logger.info("OCR havuzu hazır: %d süreç", prewarm_pool())
            except Exception:  # havuz açılamazsa OCR sırayla çalışır
                logger.exception("OCR havuzu açılamadı")
        logger.info("Isınma bitti: %.1f sn", time.perf_counter() - started)

    def close(self) -> None:
        """Kapanış: kendi başlattığımız llama-server'ı durdur, veritabanı bağlantılarını bırak."""
        try:
            self.prefetch.stop()
            self.jobs.stop()
            release = getattr(self.ingestion.embedder, "release_gpu", None)
            if release is not None:
                release()  # belge yüklerken GPU'ya alınan embedding modeli orada kalmasın
            self.models.shutdown()
        finally:
            self.engine.dispose()


def build_services(
    settings: Settings,
    *,
    embedder: Embedder | None = None,
    models: ModelControl | None = None,
) -> Services:
    """Ayarlardan bütün servisleri kurar. `embedder` ve `models` testlerde sahte verilir."""
    settings.ensure_dirs()
    engine = create_db_engine(settings.db_path)
    init_db(engine)
    sessions = make_session_factory(engine)
    ingestion = build_ingestion_service(settings, embedder, sessions)
    conversations = ConversationRepository(sessions)
    model_control: ModelControl = models if models is not None else ModelManager(settings)
    reranker = LlamaReranker(model_control.reranker_url)
    retriever = build_retriever(settings, ingestion.vectors, ingestion.embedder, reranker)
    analysis = AnalysisService(settings, ingestion, AnalysisRepository(sessions), model_control)
    chat = ChatService(
        settings,
        conversations,
        retriever,
        model_control,
        index_version=lambda: ingestion.index_version,
        analysis=analysis,
        tables=TableQuestions(ingestion) if settings.table_questions else None,
    )
    prefetch = AnalysisPrefetcher(settings, ingestion, analysis, model_control)
    return Services(
        settings=settings,
        engine=engine,
        sessions=sessions,
        ingestion=ingestion,
        conversations=conversations,
        models=model_control,
        chat=chat,
        analysis=analysis,
        search=SearchService.build(settings, ingestion.vectors, ingestion.embedder, reranker),
        jobs=IngestionQueue(ingestion, JobRepository(sessions), on_ready=prefetch.schedule),
        prefetch=prefetch,
    )
