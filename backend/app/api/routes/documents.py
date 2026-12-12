"""Doküman uçları: liste, ayrıntı, silme, sayfa metinleri, parçalar, PDF dosyası.

Yükleme (POST /api/documents) arka plan kuyruğuyla çalışır: bkz. F4.3.
"""

from fastapi import APIRouter, Response
from fastapi.responses import FileResponse

from app.api.deps import ServicesDep
from app.api.schemas.common import ERROR_RESPONSES
from app.api.schemas.documents import ChunkOut, DocumentOut, PageOut

router = APIRouter(prefix="/documents", tags=["dokümanlar"], responses=ERROR_RESPONSES)


@router.get("", response_model=list[DocumentOut])
def list_documents(services: ServicesDep) -> list[DocumentOut]:
    """Kütüphanedeki hazır dokümanlar, en yeni en üstte."""
    current = services.ingestion.index_version
    return [DocumentOut.of(d, current) for d in services.ingestion.list_documents()]


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(document_id: str, services: ServicesDep) -> DocumentOut:
    return DocumentOut.of(services.ingestion.get(document_id), services.ingestion.index_version)


@router.delete("/{document_id}", status_code=204)
def delete_document(document_id: str, services: ServicesDep) -> Response:
    """Vektörleri, PDF kopyasını ve kaydı siler; doküman sohbet kapsamlarından da çıkar."""
    services.ingestion.delete(document_id)
    services.conversations.remove_document_from_scopes(document_id)
    return Response(status_code=204)


@router.get("/{document_id}/pages", response_model=list[PageOut])
def get_document_pages(document_id: str, services: ServicesDep) -> list[PageOut]:
    """Sayfa sayfa ham metin (PDF'te göründüğü gibi)."""
    return [PageOut.of(p) for p in services.ingestion.get_pages(document_id)]


@router.get("/{document_id}/chunks", response_model=list[ChunkOut])
def get_document_chunks(document_id: str, services: ServicesDep) -> list[ChunkOut]:
    """Aramanın gördüğü parçalar, doküman içindeki sırayla."""
    return [ChunkOut.of(c) for c in services.ingestion.get_chunks(document_id)]


@router.get(
    "/{document_id}/file",
    response_class=FileResponse,
    responses={200: {"content": {"application/pdf": {}}, "description": "PDF dosyası"}},
)
def get_document_file(document_id: str, services: ServicesDep) -> FileResponse:
    """PDF'in kendisi (tarayıcının görüntüleyicisi için; `#page=N` ile sayfa açılır)."""
    info = services.ingestion.get(document_id)
    return FileResponse(
        services.ingestion.files.path(info.id),
        media_type="application/pdf",
        filename=info.filename,
        content_disposition_type="inline",
    )
