"""GET /api/health: Ollama, llama-server ve veritabanı durumu."""

from typing import Literal

from fastapi import APIRouter
from sqlalchemy import text

from app import __version__
from app.api.deps import ServicesDep
from app.api.schemas.common import ERROR_RESPONSES
from app.api.schemas.health import HealthOut

router = APIRouter(tags=["sistem"], responses=ERROR_RESPONSES)


@router.get("/health", response_model=HealthOut)
def health(services: ServicesDep) -> HealthOut:
    """Uygulamanın parçaları çalışıyor mu? Arayüz açılışta ve hata bandında bunu sorar."""
    try:
        with services.engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        database = True
    except Exception:
        database = False

    statuses = services.models.statuses()
    ollama = any(s.state != "offline" for s in statuses if s.id != "bilge-9b")
    bilge = next((s for s in statuses if s.id == "bilge-9b"), None)
    llama_server: Literal["running", "stopped", "missing"]
    if bilge is None or bilge.state == "missing":
        llama_server = "missing"
    else:
        llama_server = "running" if bilge.loaded else "stopped"

    documents = services.ingestion.list_documents()
    stale = services.ingestion.stale_documents()
    return HealthOut(
        status="ok" if database and ollama else "degraded",
        version=__version__,
        database=database,
        ollama=ollama,
        llama_server=llama_server,
        document_count=len(documents),
        index_current=not stale,
        stale_documents=len(stale),
    )
