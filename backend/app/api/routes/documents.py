"""Doküman uçları: yükleme, liste, ayrıntı, silme, sayfa metinleri, parçalar, önizleme PDF'i,
orijinal dosya ve desteklenen biçimler (F10).

Yükleme arka plan kuyruğuyla çalışır (F4.3): her dosya için bir iş döner, ilerleme
GET /api/jobs/{id}/events akışından izlenir.
"""

import mimetypes
from typing import Annotated

from fastapi import APIRouter, File, Response, UploadFile
from fastapi.responses import FileResponse

from app.api.deps import ServicesDep
from app.api.schemas.common import ERROR_RESPONSES
from app.api.schemas.documents import ChunkOut, DocumentOut, FormatsOut, PageOut
from app.api.schemas.jobs import JobOut
from app.core.errors import AppError, FileTooLargeError, UnsupportedFileError
from app.rag.ingestion.formats import SUPPORTED_EXTENSIONS, is_supported
from app.rag.ingestion.formats.legacy import find_soffice
from app.rag.ingestion.formats.ocr import OcrEngine

router = APIRouter(prefix="/documents", tags=["dokümanlar"], responses=ERROR_RESPONSES)


@router.get("", response_model=list[DocumentOut])
def list_documents(services: ServicesDep) -> list[DocumentOut]:
    """Kütüphanedeki hazır dokümanlar, en yeni en üstte."""
    current = services.ingestion.index_version
    return [DocumentOut.of(d, current) for d in services.ingestion.list_documents()]


@router.get("/formats", response_model=FormatsOut)
def get_formats(services: ServicesDep) -> FormatsOut:
    """Yüklenebilen uzantılar; OCR ve LibreOffice kurulu mu (arayüz uyarı göstersin diye)."""
    options = services.ingestion.convert_options
    ocr = OcrEngine(options.tessdata_dir, options.ocr_languages)
    return FormatsOut(
        extensions=list(SUPPORTED_EXTENSIONS),
        ocr=ocr.available,
        legacy=find_soffice(options.libreoffice_path) is not None,
    )


async def _read_upload(upload: UploadFile, limit: int) -> bytes:
    """Dosyayı okur; uzantısı desteklenmiyorsa ya da sınırı aşıyorsa uygulama hatası atar.
    İçeriğin uzantıyla uyuşup uyuşmadığına okuyucu karar verir (F1.3, F10.2)."""
    name = upload.filename or "adsız"
    if not is_supported(name):
        raise UnsupportedFileError(detail=name)
    data = await upload.read(limit + 1)
    if len(data) > limit:
        raise FileTooLargeError(
            detail=name,
            user_message=f"Dosya çok büyük. En fazla {limit // (1024 * 1024)} MB yüklenebilir.",
        )
    return data


@router.post("", response_model=list[JobOut], status_code=202)
async def upload_documents(
    files: Annotated[
        list[UploadFile],
        File(description="Bir ya da daha fazla doküman (PDF, Word, PowerPoint, Excel, …)"),
    ],
    services: ServicesDep,
) -> list[JobOut]:
    """Dokümanları sıraya koyar; her dosya için bir iş döner (sıra = gönderim sırası).

    Bir dosya geçersizse (desteklenmeyen biçim, çok büyük) o dosyanın işi hemen başarısız
    döner; diğer dosyalar yine işlenir.
    """
    limit = services.settings.max_upload_mb * 1024 * 1024
    jobs = []
    for upload in files:
        name = upload.filename or "adsız"
        try:
            data = await _read_upload(upload, limit)
        except AppError as exc:
            jobs.append(services.jobs.reject(name, exc))
            continue
        jobs.append(services.jobs.submit(data, name))
    return [JobOut.of(j) for j in jobs]


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(document_id: str, services: ServicesDep) -> DocumentOut:
    return DocumentOut.of(services.ingestion.get(document_id), services.ingestion.index_version)


@router.delete("/{document_id}", status_code=204)
def delete_document(document_id: str, services: ServicesDep) -> Response:
    """Vektörleri, dosyaları ve kaydı siler; doküman sohbet kapsamlarından da çıkar."""
    services.ingestion.delete(document_id)
    services.conversations.remove_document_from_scopes(document_id)
    return Response(status_code=204)


@router.get("/{document_id}/pages", response_model=list[PageOut])
def get_document_pages(document_id: str, services: ServicesDep) -> list[PageOut]:
    """Sayfa sayfa ham metin (PDF'te göründüğü gibi; taranmış sayfada OCR metni)."""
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
    """Önizleme PDF'i (tarayıcının görüntüleyicisi için; `#page=N` ile sayfa/slayt açılır).
    PDF yüklendiyse dosyanın kendisi; diğer biçimlerde uygulamanın ürettiği önizleme."""
    info = services.ingestion.get(document_id)
    name = info.filename if info.extension == ".pdf" else f"{info.filename} (önizleme).pdf"
    return FileResponse(
        services.ingestion.files.path(info.id),
        media_type="application/pdf",
        filename=name,
        content_disposition_type="inline",
    )


@router.get(
    "/{document_id}/original",
    response_class=FileResponse,
    responses={200: {"content": {"application/octet-stream": {}}, "description": "Orijinal"}},
)
def get_document_original(document_id: str, services: ServicesDep) -> FileResponse:
    """Yüklenen dosyanın kendisi (ör. .docx), indirme olarak."""
    info = services.ingestion.get(document_id)
    path = services.ingestion.files.original_path(info.id, info.extension)
    media_type = mimetypes.guess_type(info.filename)[0] or "application/octet-stream"
    return FileResponse(path, media_type=media_type, filename=info.filename)
