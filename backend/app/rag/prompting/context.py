"""Bağlam (kaynaklar) kurucu (F3.4): arama sonuçlarını isteme girecek metne çevirir.

Üç biçim:
  - v1:       "[Sayfa 3]\n<metin>\n\n" (v1 `baglam_hazirla`, birebir; dosya adı yok)
  - numbered: "[1] isg_kanunu_6331.pdf · sayfa 3\n<metin>" kaynaklar boş satırla ayrılır.
              Parçanın maddesi biliniyorsa yazılır: "… · MADDE 6 – Dersler · sayfa 3" (F13.6).
              Numara, cevaptaki atıfla ([1]) kaynağı eşleştirmek için kullanılır.
  - grouped:  (F14.3) parçalar belge başlığı altında toplanır ve belgedeki sırasıyla yazılır;
              aynı maddenin parçaları yan yana gelir, model hangi kuralın hangi belgeden
              geldiğini karıştırmaz. Yalnız bir birimi ilgilendiren belgeye uyarı notu eklenir.
Token bütçesi: kaynaklar sırayla eklenir; bütçeyi aşacak kaynak ve sonrakiler atılır
(en alakalı olanlar önde olduğu için en az alakalılar düşer). Tahmin: Türkçede Ministral
~2,95 karakter/token ölçüldü (F3.4); güvenli tarafta kalmak için 2,5 kullanılır.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import PurePath

from app.rag.query.units import is_unit_specific
from app.rag.types import ScoredChunk, StoredChunk

CHARS_PER_TOKEN = 2.5
UNIT_NOTE = " (DİKKAT: yalnız bu birimin kuralları, herkes için geçerli değildir)"


def estimate_tokens(text: str) -> int:
    return math.ceil(len(text) / CHARS_PER_TOKEN)


@dataclass(frozen=True)
class SourceRef:
    """İsteme giren bir kaynak: numarası (atıf), parça ve arama skoru."""

    number: int
    chunk: StoredChunk
    score: float


def _render(number: int, chunk: StoredChunk, fmt: str) -> str:
    if fmt == "v1":
        return f"[Sayfa {chunk.page}]\n{chunk.text}\n\n"
    if fmt == "numbered":
        heading = f" · {chunk.heading}" if chunk.heading else ""
        return f"[{number}] {chunk.filename}{heading} · sayfa {chunk.page}\n{chunk.text}"
    raise ValueError(f"Bilinmeyen kaynak biçimi: {fmt}")


def build_sources(
    hits: Sequence[ScoredChunk],
    fmt: str = "numbered",
    token_budget: int | None = None,
    max_chars: int | None = None,
) -> tuple[str, list[SourceRef]]:
    """(isteme girecek kaynak metni, kullanılan kaynaklar). İki sınır da verilirse küçüğü
    geçerli olur."""
    if max_chars is not None:
        limit = math.ceil(max_chars / CHARS_PER_TOKEN)
        token_budget = limit if token_budget is None else min(token_budget, limit)
    if fmt == "grouped":
        return _grouped(hits, token_budget)
    separator = "" if fmt == "v1" else "\n\n"
    blocks: list[str] = []
    refs: list[SourceRef] = []
    used = 0
    for hit in hits:
        number = len(refs) + 1
        block = _render(number, hit.chunk, fmt)
        cost = estimate_tokens(block + separator)
        if token_budget is not None and refs and used + cost > token_budget:
            break  # ilk kaynak her durumda girer
        blocks.append(block)
        refs.append(SourceRef(number, hit.chunk, hit.score))
        used += cost
    return separator.join(blocks), refs


def _grouped(hits: Sequence[ScoredChunk], token_budget: int | None) -> tuple[str, list[SourceRef]]:
    chosen: list[ScoredChunk] = []
    used = 0
    for hit in hits:
        cost = estimate_tokens(hit.chunk.text) + 24  # 24: numara, madde adı ve belge başlığı payı
        if token_budget is not None and chosen and used + cost > token_budget:
            break
        chosen.append(hit)
        used += cost
    documents: dict[str, list[ScoredChunk]] = {}
    for hit in chosen:  # belgeler en iyi parçalarının sırasıyla
        documents.setdefault(hit.chunk.document_id, []).append(hit)
    blocks: list[str] = []
    refs: list[SourceRef] = []
    for group in documents.values():
        filename = group[0].chunk.filename
        note = UNIT_NOTE if is_unit_specific(filename) else ""
        blocks.append(f"### Belge: {PurePath(filename).stem}{note}")
        for hit in sorted(group, key=lambda h: h.chunk.chunk_index):
            chunk = hit.chunk
            refs.append(SourceRef(len(refs) + 1, chunk, hit.score))
            heading = f"{chunk.heading} · " if chunk.heading else ""
            blocks.append(f"[{len(refs)}] {heading}sayfa {chunk.page}\n{chunk.text}")
    return "\n\n".join(blocks), refs
