"""Biçim okuyucularının ortak tipleri (F10.2, PLAN K-30).

Her okuyucu aynı şeyi üretir: `Converted`.
  pdf    : önizleme PDF'i. Arayüz bunu gösterir; kaynak bağlantısı "#page=N" bu PDF'in sayfasını
           açar. PDF yüklenmişse dosyanın kendisidir; diğer biçimlerde biz üretiriz.
  pages  : aramaya giden metin, önizleme PDF'inin sayfa numaralarıyla. Parçalayıcı, embedding
           ve arama bu listeyi görür; dosyanın biçimini bilmezler.
  notes  : kullanıcıya gösterilecek kısa bilgiler ("3 sayfa OCR ile okundu" gibi).
Böylece "neyi nereden aldı" sorusunun cevabı her biçimde aynıdır: önizleme PDF'inin N. sayfası.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from app.rag.tables.data import Table
from app.rag.types import Page

ProgressCallback = Callable[[float, str], None]


def no_progress(_ratio: float, _message: str) -> None:
    return None


@dataclass(frozen=True)
class ConvertOptions:
    """Okuyucuların ayarları (Settings'ten kurulur; testlerde doğrudan verilir)."""

    tessdata_dir: Path | None = None
    ocr_languages: str = "tur+eng"
    ocr_dpi: int = 300
    ocr_min_chars: int = 25
    libreoffice_path: Path | None = None
    table_max_rows: int = 50000
    table_rows_per_page: int = 40
    table_preview_rows: int = 1000  # bundan uzun tabloda satırlar vektöre çevrilmez (F16.2)
    max_ocr_images: int = 60  # Word/PowerPoint içindeki resimlerden en fazla kaçı OCR'lanır


@dataclass
class Converted:
    kind: str  # pdf | image | docx | pptx | xlsx | csv | text | markdown | html
    pdf: bytes
    pages: list[Page]
    ocr_pages: list[int] = field(default_factory=list)  # OCR ile okunan önizleme sayfaları
    notes: list[str] = field(default_factory=list)
    tables: list[Table] = field(default_factory=list)  # sorgulanabilir tablolar (F16.2)

    @property
    def page_count(self) -> int:
        return len(self.pages)
