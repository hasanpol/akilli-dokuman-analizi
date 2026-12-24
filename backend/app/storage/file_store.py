"""Doküman dosya deposu (F1.4, F10.3): data/documents/

    <parmak_izi>.pdf             önizleme PDF'i (PDF yüklendiyse dosyanın kendisi)
    <parmak_izi>.original.docx   PDF olmayan dosyanın orijinali ("Orijinali indir")
    <parmak_izi>.pages.json      sayfa metinleri (OCR bir kez yapılır; yeniden indeksleme ve
                                 "Metin" sekmesi bu dosyayı okur)
    <parmak_izi>.tables.db       Excel/CSV satırları (F16.2, table_store.py)
    <parmak_izi>.thumb.png       ilk sayfanın küçük resmi (F12.5; ilk istendiğinde üretilir)

v2.0'da yüklenen dokümanlarda yalnız <parmak_izi>.pdf vardır; sayfa metni gerektiğinde PDF'ten
okunur (geriye uyumlu).
Kimlik yalnızca 16 karakterlik onaltılık (hex) parmak izi olabilir; böylece dışarıdan gelen
bir kimlikle ("../../x" gibi) klasör dışına dosya yazılamaz. Uzantı da sabit bir listeden gelir.
"""

import json
import re
from pathlib import Path

import pymupdf

from app.core.errors import DocumentNotFoundError
from app.rag.types import Page

_VALID_ID = re.compile(r"[0-9a-f]{16}")
_VALID_EXTENSION = re.compile(r"\.[a-z0-9]{1,9}")
THUMBNAIL_WIDTH = 320  # piksel; kart ızgarasında ~160 px genişlik, yüksek DPI ekran için 2 katı


class FileStore:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _check(document_id: str) -> None:
        if not _VALID_ID.fullmatch(document_id):
            raise ValueError(f"Geçersiz doküman kimliği: {document_id!r}")

    # ------------------------------------------------------------ önizleme PDF'i
    def path(self, document_id: str) -> Path:
        self._check(document_id)
        return self.root / f"{document_id}.pdf"

    def save(self, document_id: str, data: bytes) -> Path:
        target = self.path(document_id)
        target.write_bytes(data)
        return target

    def read(self, document_id: str) -> bytes:
        target = self.path(document_id)
        if not target.exists():
            raise DocumentNotFoundError(detail=str(target))
        return target.read_bytes()

    def exists(self, document_id: str) -> bool:
        return self.path(document_id).exists()

    # ------------------------------------------------------------ orijinal dosya
    def original_path(self, document_id: str, extension: str) -> Path:
        """PDF'in orijinali önizlemenin kendisidir; diğer biçimler ayrı saklanır."""
        if extension == ".pdf":
            return self.path(document_id)
        self._check(document_id)
        if not _VALID_EXTENSION.fullmatch(extension):
            raise ValueError(f"Geçersiz uzantı: {extension!r}")
        return self.root / f"{document_id}.original{extension}"

    def save_original(self, document_id: str, extension: str, data: bytes) -> None:
        if extension != ".pdf":
            self.original_path(document_id, extension).write_bytes(data)

    # ------------------------------------------------------------ sayfa metinleri
    def pages_path(self, document_id: str) -> Path:
        self._check(document_id)
        return self.root / f"{document_id}.pages.json"

    def save_pages(self, document_id: str, pages: list[Page]) -> None:
        payload = [
            {"number": p.number, "text": p.text, **({} if p.searchable else {"searchable": False})}
            for p in pages
        ]
        self.pages_path(document_id).write_text(
            json.dumps(payload, ensure_ascii=False), encoding="utf-8"
        )

    def read_pages(self, document_id: str) -> list[Page] | None:
        """Saklanan sayfa metinleri; v2.0'dan kalan dokümanda yoktur (None)."""
        target = self.pages_path(document_id)
        if not target.exists():
            return None
        payload = json.loads(target.read_text(encoding="utf-8"))
        return [
            Page(int(p["number"]), str(p["text"]), bool(p.get("searchable", True))) for p in payload
        ]

    # ------------------------------------------------------------ tablo satırları
    def tables_path(self, document_id: str) -> Path:
        self._check(document_id)
        return self.root / f"{document_id}.tables.db"

    # ------------------------------------------------------------ küçük resim
    def thumbnail(self, document_id: str) -> Path:
        """Önizleme PDF'inin ilk sayfasının PNG küçük resmi. İlk istendiğinde üretilir ve
        saklanır; doküman kimliği içeriğin parmak izi olduğu için resim eskimez."""
        target = self.root / f"{document_id}.thumb.png"
        if target.exists():
            return target
        source = self.path(document_id)
        if not source.exists():
            raise DocumentNotFoundError(detail=str(source))
        with pymupdf.open(source) as pdf:
            page = pdf[0]
            zoom = THUMBNAIL_WIDTH / max(page.rect.width, 1)
            pixmap = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
            pixmap.save(target)
        return target

    # ------------------------------------------------------------ silme
    def delete(self, document_id: str) -> None:
        """Dokümanın bütün dosyalarını siler (önizleme, orijinal, sayfa metinleri)."""
        self._check(document_id)
        for target in self.root.glob(f"{document_id}.*"):
            target.unlink(missing_ok=True)
