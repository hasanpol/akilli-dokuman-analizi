"""Uygulama fabrikası (F4.1): FastAPI uygulamasını kurar.

Geliştirmede çalıştırma (proje kökünde):  scripts\\dev-backend.ps1
    = uvicorn --factory app.main:create_app --reload --port 8000
Belge: http://127.0.0.1:8000/docs (OpenAPI, deneme yapılabilir)
Üretim modu (F9.1): frontend/dist varsa arayüz de http://127.0.0.1:8000/ adresinden açılır.

Yaşam döngüsü (lifespan):
  açılış  → günlük ayarı, servisler (tek SQLite motoru), yarım kalanların temizliği,
            BİLGE boşta kapatma zamanlayıcısı
  kapanış → zamanlayıcı durur, llama-server (yalnız bizim başlattığımız) kapanır,
            veritabanı bağlantıları bırakılır
"""

import asyncio
import logging
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.routing import APIRoute

from app import __version__
from app.api.errors import register_error_handlers
from app.api.frontend import install_frontend
from app.api.middleware import RequestLogMiddleware
from app.api.openapi import install_openapi
from app.api.routes import api_router
from app.api.schemas.events import ANALYSIS_EVENT_MODELS, CHAT_EVENT_MODELS
from app.api.schemas.jobs import JOB_EVENT_MODELS
from app.core.config import Settings, get_settings
from app.core.logging import configure_logging
from app.services.container import Services, build_services

logger = logging.getLogger(__name__)

ServicesFactory = Callable[[Settings], Services]

TAGS = [
    {"name": "sistem", "description": "Sağlık kontrolü"},
    {"name": "modeller", "description": "3 dil modelinin durumu ve etkinleştirme"},
    {"name": "dokümanlar", "description": "Kütüphane: yükleme, liste, sayfalar, parçalar, PDF"},
    {"name": "yükleme işleri", "description": "Arka planda PDF işleme ve ilerleme akışı"},
    {"name": "laboratuvar", "description": "Arama sıraları, skorlar, istem önizlemesi"},
    {"name": "sohbetler", "description": "Sohbetler ve soru-cevap akışı (SSE)"},
    {"name": "kayıtlar", "description": "Sorgu kaydının CSV dışa aktarımı"},
]


def _operation_id(route: APIRoute) -> str:
    """OpenAPI işlem adı = Python fonksiyon adı (frontend tiplerinde okunur adlar için)."""
    return route.name


async def _watch_idle_model(services: Services) -> None:
    """BİLGE belli süre kullanılmazsa llama-server'ı kapatır (VRAM boşalsın)."""
    while True:
        await asyncio.sleep(services.settings.idle_check_seconds)
        try:
            await run_in_threadpool(services.models.shutdown_if_idle)
        except Exception:
            logger.exception("Boşta model kontrolü başarısız")


def create_app(
    settings: Settings | None = None,
    *,
    services_factory: ServicesFactory | None = None,
    configure_logs: bool = True,
) -> FastAPI:
    """Uygulamayı kurar. Testler sahte servis kurucusu verir ve günlük ayarını kapatır."""
    config = settings or get_settings()
    build = services_factory or build_services

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        if configure_logs:
            configure_logging(config.logs_dir)
        services = build(config)
        services.start()
        app.state.services = services
        watcher = asyncio.create_task(_watch_idle_model(services))
        logger.info("Uygulama hazır (veri klasörü: %s)", config.data_dir)
        try:
            yield
        finally:
            watcher.cancel()
            with suppress(asyncio.CancelledError):
                await watcher
            services.close()
            logger.info("Uygulama kapandı")

    app = FastAPI(
        title="Akıllı Doküman Analizi API",
        version=__version__,
        description="Türkçe PDF'lere yerel dil modelleriyle, kaynak gösteren soru-cevap.",
        openapi_tags=TAGS,
        generate_unique_id_function=_operation_id,
        lifespan=lifespan,
    )
    register_error_handlers(app)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RequestLogMiddleware)
    app.include_router(api_router)
    install_openapi(app, CHAT_EVENT_MODELS + JOB_EVENT_MODELS + ANALYSIS_EVENT_MODELS)
    install_frontend(app, config.frontend_dist)  # en sonda: yakalayıcı rota (F9.1)
    return app
