"""Çok biçimli doküman okuma (F10.2, PLAN K-30): her dosya → önizleme PDF'i + sayfa metinleri.

    convert(data, filename, options, progress) → Converted

Biçim önce uzantıdan anlaşılır, sonra içeriğin imzasıyla (ilk baytlar) doğrulanır:
  - ".docx" uzantılı ama içi eski Word (OLE) olan dosya, yeniden adlandırılmış bir .doc'tur
    → eski biçim yolu
  - Office'in parolalı dosyaları da OLE kabıdır ve içinde "EncryptedPackage" geçer → parolalı hatası
  - uzantısı bilinmeyen ama "%PDF-" ile başlayan dosya → PDF
"""

from pathlib import Path

from app.core.errors import DocumentEncryptedError, UnsupportedFileError
from app.rag.ingestion.formats.base import (
    Converted,
    ConvertOptions,
    ProgressCallback,
    no_progress,
)
from app.rag.ingestion.formats.image import convert_image
from app.rag.ingestion.formats.legacy import LEGACY_TARGETS, convert_legacy
from app.rag.ingestion.formats.pdf import convert_pdf
from app.rag.ingestion.formats.sheets import convert_csv, convert_xlsx
from app.rag.ingestion.formats.slides import convert_pptx
from app.rag.ingestion.formats.text import convert_html, convert_markdown, convert_text
from app.rag.ingestion.formats.word import convert_docx

KINDS: dict[str, str] = {
    ".pdf": "pdf",
    ".png": "image",
    ".jpg": "image",
    ".jpeg": "image",
    ".tif": "image",
    ".tiff": "image",
    ".bmp": "image",
    ".gif": "image",
    ".webp": "image",
    ".docx": "docx",
    ".pptx": "pptx",
    ".xlsx": "xlsx",
    ".xlsm": "xlsx",
    ".csv": "csv",
    ".txt": "text",
    ".md": "markdown",
    ".markdown": "markdown",
    ".html": "html",
    ".htm": "html",
    **{ext: "legacy" for ext in LEGACY_TARGETS},
}
SUPPORTED_EXTENSIONS = tuple(KINDS)

_CONVERTERS = {
    "pdf": convert_pdf,
    "image": convert_image,
    "docx": convert_docx,
    "pptx": convert_pptx,
    "xlsx": convert_xlsx,
    "csv": convert_csv,
    "text": convert_text,
    "markdown": convert_markdown,
    "html": convert_html,
}
_OLE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
_ENCRYPTED_MARK = "EncryptedPackage".encode("utf-16-le")
_OOXML_TO_LEGACY = {".docx": ".doc", ".pptx": ".ppt", ".xlsx": ".xls", ".xlsm": ".xls"}


def extension_of(filename: str) -> str:
    return Path(filename).suffix.lower()


def is_supported(filename: str) -> bool:
    return extension_of(filename) in KINDS


def convert(
    data: bytes,
    filename: str,
    options: ConvertOptions | None = None,
    progress: ProgressCallback | None = None,
) -> Converted:
    options = options or ConvertOptions()
    report = progress or no_progress
    extension = extension_of(filename)
    kind = KINDS.get(extension)
    if kind is None:
        if data.lstrip()[:5] == b"%PDF-":
            kind = "pdf"
        else:
            raise UnsupportedFileError(detail=filename)

    if data.startswith(_OLE) and kind != "legacy":
        if _ENCRYPTED_MARK in data:
            raise DocumentEncryptedError(detail=filename)
        if extension in _OOXML_TO_LEGACY:  # yeni uzantılı eski dosya
            extension, kind = _OOXML_TO_LEGACY[extension], "legacy"

    notes: list[str] = []
    if kind == "legacy":
        report(0.02, "LibreOffice ile çevriliyor")
        data, new_extension = convert_legacy(data, extension, options.libreoffice_path)
        notes.append(f"Eski biçim ({extension}) LibreOffice ile {new_extension}'e çevrildi.")
        kind = KINDS[new_extension]

    result = _CONVERTERS[kind](data, options, report)
    result.notes[:0] = notes
    return result


__all__ = [
    "SUPPORTED_EXTENSIONS",
    "ConvertOptions",
    "Converted",
    "convert",
    "extension_of",
    "is_supported",
]
