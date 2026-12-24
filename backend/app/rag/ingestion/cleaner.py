"""Metin temizliği (F1.3).

İki mod var:
  "none"  : metne dokunmaz. v1 ile birebir aynı parçaları üretir (varsayılan).
  "basic" : Unicode NFC, satır sonunda bölünmüş kelimeleri birleştirme, fazla boşlukları
            ve art arda boş satırları sadeleştirme.
Hangisinin aramayı iyileştirdiği F2'de ölçülür; ölçülmeden varsayılan değişmez (PLAN §5.1).
"""

import re
import unicodedata
from dataclasses import replace

from app.rag.types import Page

CLEAN_MODES = ("none", "basic")

# "sağ-\nlık" → "sağlık": satır sonunda tireyle bölünmüş kelime (iki tarafta da harf var)
_HYPHEN_BREAK = re.compile(r"(\w)-\n(\w)")
_SPACES = re.compile(r"[ \t ]+")
_BLANK_LINES = re.compile(r"\n{3,}")


def clean_text(text: str, mode: str = "none") -> str:
    if mode not in CLEAN_MODES:
        raise ValueError(f"Bilinmeyen temizlik modu: {mode!r}. Seçenekler: {CLEAN_MODES}")
    if mode == "none":
        return text
    text = unicodedata.normalize("NFC", text)
    text = _HYPHEN_BREAK.sub(r"\1\2", text)
    text = _SPACES.sub(" ", text)
    text = "\n".join(line.strip() for line in text.split("\n"))
    text = _BLANK_LINES.sub("\n\n", text)
    return text.strip()


def clean_pages(pages: list[Page], mode: str = "none") -> list[Page]:
    return [replace(p, text=clean_text(p.text, mode)) for p in pages]
