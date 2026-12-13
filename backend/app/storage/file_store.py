"""Doküman dosya deposu (F1.4, F10.3): data/documents/

    <parmak_izi>.pdf             önizleme PDF'i (PDF yüklendiyse dosyanın kendisi)
    <parmak_izi>.original.docx   PDF olmayan dosyanın orijinali ("Orijinali indir")
    <parmak_izi>.pages.json      sayfa metinleri (OCR bir kez yapılır; yeniden indeksleme ve
                                 "Metin" sekmesi bu dosyayı okur)

v2.0'da yüklenen dokümanlarda yalnız <parmak_izi>.pdf vardır; sayfa metni gerektiğinde PDF'ten
okunur (geriye uyumlu).
Kimlik yalnızca 16 karakterlik onaltılık (hex) parmak izi olabilir; böylece dışarıdan gelen
bir kimlikle ("../../x" gibi) klasör dışına dosya yazılamaz. Uzantı da sabit bir listeden gelir.
"""

import json
import re
from pathlib import Path

from app.core.errors import DocumentNotFoundError
from app.rag.types import Page

_VALID_ID = re.compile(r"[0-9a-f]{16}")
_VALID_EXTENSION = re.compile(r"\.[a-z0-9]{1,9}")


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
        payload = [{"number": p.number, "text": p.text} for p in pages]
        self.pages_path(document_id).write_text(
            json.dumps(payload, ensure_ascii=False), encoding="utf-8"
        )

    def read_pages(self, document_id: str) -> list[Page] | None:
        """Saklanan sayfa metinleri; v2.0'dan kalan dokümanda yoktur (None)."""
        target = self.pages_path(document_id)
        if not target.exists():
            return None
        payload = json.loads(target.read_text(encoding="utf-8"))
        return [Page(number=int(p["number"]), text=str(p["text"])) for p in payload]

    # ------------------------------------------------------------ silme
    def delete(self, document_id: str) -> None:
        """Dokümanın bütün dosyalarını siler (önizleme, orijinal, sayfa metinleri)."""
        self._check(document_id)
        for target in self.root.glob(f"{document_id}.*"):
            target.unlink(missing_ok=True)
