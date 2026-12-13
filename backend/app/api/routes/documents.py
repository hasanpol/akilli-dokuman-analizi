"""Doküman uçları: yükleme, liste, ayrıntı, silme, sayfa metinleri, parçalar, önizleme PDF'i,
orijinal dosya ve desteklenen biçimler (F10).

Yükleme arka plan kuyruğuyla çalışır (F4.3): her dosya için bir iş döner, ilerleme
GET /api/jobs/{id}/events akışından izlenir.
"""

import mimetypes
import threading
from collections.abc import AsyncIterator, Iterator
from typing import Annotated

from fastapi import APIRouter, File, Response, UploadFile
from fastapi.responses import FileResponse

from app.api.deps import ServicesDep
from app.api.openapi import event_stream_doc
from app.api.schemas.common import ERROR_RESPONSES
from app.api.schemas.documents import (
    AnalysisCreate,
    AnalysisOut,
    ChunkOut,
    DocumentOut,
    FormatsOut,
    PageOut,
)
from app.api.schemas.events import (
    ANALYSIS_EVENT_MODELS,
    AnalysisDoneData,
    AnalysisStatusData,
    ErrorEventData,
    TokenEventData,
)
from app.api.schemas.jobs import JobOut
from app.api.sse import KEEPALIVE, EventStreamResponse, format_event, stream_from_thread
from app.core.errors import AppError, FileTooLargeError, UnsupportedFileError
from app.rag.ingestion.formats import SUPPORTED_EXTENSIONS, is_supported
from app.rag.ingestion.formats.legacy import find_soffice
from app.rag.ingestion.formats.ocr import OcrEngine
from app.services.analysis import (
    AnalysisDone,
    AnalysisError,
    AnalysisEvent,
    AnalysisStatus,
    AnalysisToken,
)

router = APIRouter(prefix="/documents", tags=["dokümanlar"], responses=ERROR_RESPONSES)


@router.get("", response_model=list[DocumentOut])
def list_documents(services: ServicesDep) -> list[DocumentOut]:
    """Kütüphanedeki hazır dokümanlar, en yeni en üstte."""
    current = services.ingestion.index_version
    state = services.prefetch.state
    return [DocumentOut.of(d, current, state(d.id)) for d in services.ingestion.list_documents()]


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
    return DocumentOut.of(
        services.ingestion.get(document_id),
        services.ingestion.index_version,
        services.prefetch.state(document_id),
    )


@router.delete("/{document_id}", status_code=204)
def delete_document(document_id: str, services: ServicesDep) -> Response:
    """Vektörleri, dosyaları ve kaydı siler; doküman sohbet kapsamlarından ve yükleme
    geçmişinden de çıkar."""
    services.prefetch.forget(document_id)
    services.ingestion.delete(document_id)
    services.conversations.remove_document_from_scopes(document_id)
    services.jobs.jobs.delete_finished_for_document(document_id)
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
    "/{document_id}/thumbnail",
    response_class=FileResponse,
    responses={200: {"content": {"image/png": {}}, "description": "İlk sayfanın küçük resmi"}},
)
def get_document_thumbnail(document_id: str, services: ServicesDep) -> FileResponse:
    """Doküman kartı için ilk sayfanın küçük resmi (F12.5). Tarayıcı bir gün saklayabilir:
    kimlik içeriğin parmak izi olduğundan resim değişmez."""
    info = services.ingestion.get(document_id)
    return FileResponse(
        services.ingestion.files.thumbnail(info.id),
        media_type="image/png",
        headers={"Cache-Control": "private, max-age=86400"},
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


# ---------------------------------------------------------------- analiz (F10.6)
@router.get("/{document_id}/analysis", response_model=AnalysisOut | None)
def get_analysis(document_id: str, services: ServicesDep) -> AnalysisOut | None:
    """Saklı analiz raporu (son oluşturulan); yoksa null."""
    info = services.analysis.get(document_id)
    return AnalysisOut.of(info) if info is not None else None


def analysis_event_data(
    event: AnalysisEvent,
) -> AnalysisStatusData | TokenEventData | AnalysisDoneData | ErrorEventData:
    match event:
        case AnalysisStatus():
            return AnalysisStatusData(message=event.message, ratio=round(event.ratio, 3))
        case AnalysisToken():
            return TokenEventData(text=event.text)
        case AnalysisDone():
            return AnalysisDoneData(analysis=AnalysisOut.of(event.analysis), cached=event.cached)
        case AnalysisError():
            return ErrorEventData(code=event.code, message=event.message)


@router.post(
    "/{document_id}/analysis",
    response_class=EventStreamResponse,
    responses=event_stream_doc(
        "Olay akışı: status… → token… → done (ya da error)", ANALYSIS_EVENT_MODELS
    ),
)
def create_analysis(
    document_id: str, body: AnalysisCreate, services: ServicesDep
) -> EventStreamResponse:
    """Dokümanın tamamını okuyup analiz raporu yazar (map-reduce) ve saklar.

    Saklı rapor varsa ve `force` yoksa model çalışmaz, rapor hemen `done` ile döner. Uzun
    dokümanda dakikalar sürebilir; ilerleme `status` olaylarıyla gelir. İstemci bağlantıyı
    keserse üretim durur, yarım rapor saklanmaz.
    """
    services.ingestion.get(document_id)  # yoksa akış açılmadan 404
    if body.model_id is not None:
        services.models.spec(body.model_id)

    def produce(cancel: threading.Event) -> Iterator[AnalysisEvent]:
        try:
            with services.prefetch.interactive():  # önden analiz beklesin (F11.5)
                yield from services.analysis.analyze(document_id, body.model_id, body.force, cancel)
        finally:
            services.models.touch()

    async def events() -> AsyncIterator[str]:
        async for event in stream_from_thread(produce):
            yield KEEPALIVE if event is None else format_event(analysis_event_data(event))

    return EventStreamResponse(events())
