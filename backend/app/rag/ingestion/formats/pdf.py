"""PDF okuyucusu (F10.2): metinli sayfalar v2.0 ile birebir aynı, taranmış sayfalar OCR'lı.

Metinli PDF'in yolu değişmez (`load_pdf` ile aynı `get_text`): ölçülmüş kalite kapıları (Q1–Q9)
bu yolda alındı. Yalnızca metni olmayan ya da okunamayan sayfa OCR'lanır (karışık PDF'lerde
yalnız o sayfalar). Önizleme PDF'i dosyanın kendisidir.
"""

import pymupdf

from app.core.errors import OcrUnavailableError, PdfEncryptedError, PdfUnreadableError
from app.rag.ingestion.formats.base import Converted, ConvertOptions, ProgressCallback
from app.rag.ingestion.formats.ocr import OcrEngine, needs_ocr, read_pdf_pages
from app.rag.types import Page


def open_pdf(data: bytes) -> pymupdf.Document:
    try:
        document = pymupdf.open(stream=data, filetype="pdf")
    except Exception as exc:  # PyMuPDF bozuk dosyada farklı hata türleri verebiliyor
        raise PdfUnreadableError(detail=f"{type(exc).__name__}: {exc}") from exc
    if not document.is_pdf:
        # PyMuPDF içeriğe bakıp HTML/metin dosyasını da açabiliyor (F4.3'te bulundu).
        format_name = document.metadata.get("format", "?")
        document.close()
        raise PdfUnreadableError(detail=f"PDF değil: {format_name}")
    if document.needs_pass:
        document.close()
        raise PdfEncryptedError()
    return document


def convert_pdf(data: bytes, options: ConvertOptions, progress: ProgressCallback) -> Converted:
    ocr = OcrEngine(options.tessdata_dir, options.ocr_languages, options.ocr_dpi)
    document = open_pdf(data)
    try:
        texts = [str(page.get_text()) for page in document]
        todo = [
            i for i, page in enumerate(document) if needs_ocr(page, texts[i], options.ocr_min_chars)
        ]
        notes: list[str] = []
        done: list[int] = []
        if todo and ocr.available:
            progress(0.0, f"OCR: {len(todo)} sayfa okunuyor")
            read = read_pdf_pages(
                data,
                todo,
                ocr,
                lambda finished, total: progress(
                    finished / (total + 1), f"OCR: sayfa {finished} / {total}"
                ),
            )
            for i in todo:
                texts[i] = read[i]
                done.append(i + 1)
            notes.append(_ocr_note(len(done), document.page_count))
        elif todo:
            if len(todo) == document.page_count:
                raise OcrUnavailableError(detail=f"{len(todo)} sayfa taranmış")
            notes.append(
                f"{len(todo)} sayfa taranmış görünüyor ama OCR kurulu olmadığı için okunamadı "
                "(scripts\\setup-ocr.ps1)."
            )
        pages = [Page(number=i + 1, text=t) for i, t in enumerate(texts)]
        return Converted("pdf", data, pages, ocr_pages=done, notes=notes)
    finally:
        document.close()


def _ocr_note(count: int, total: int) -> str:
    if count == total:
        return f"Taranmış belge: {count} sayfanın tamamı OCR ile okundu."
    return f"{count} / {total} sayfa taranmış; bu sayfalar OCR ile okundu."
