"""Komşu parça genişletme (F11.7a, PLAN K-40).

Parçalayıcı metni ~1000 karakterlik dilimlere böler. Bir maddenin sonu ya da bir tablonun
devamı bazen bir sonraki parçaya düşer ve model cevabın yarısını görür. Bu sarmalayıcı,
asıl aramanın bulduğu her parçaya aynı sayfadaki önceki/sonraki parçanın metnini ekler.

  - Sıralama ve skor değişmez: yalnız parçanın metni uzar.
  - Parçalayıcının örtüşmesi (chunk_overlap) ikinci kez yazılmaz.
  - Sonuçlarda zaten bulunan bir parça komşu olarak tekrar eklenmez.
  - Başka sayfadaki komşu eklenmez; atıftaki sayfa numarası doğru kalır.
"""

from collections.abc import Sequence
from dataclasses import replace
from typing import Protocol

from app.rag.retrieval.base import Retriever
from app.rag.types import ScoredChunk, StoredChunk


class ChunkLookup(Protocol):
    """Kimliği bilinen parçaları getiren kaynak (storage.VectorStore sağlar)."""

    def get_chunks(self, chunk_ids: Sequence[str]) -> dict[str, StoredChunk]: ...


def merge_overlap(left: str, right: str, max_overlap: int = 400) -> str:
    """İki ardışık parçayı birleştirir; örtüşen kısım (sol sonu = sağ başı) bir kez yazılır."""
    limit = min(len(left), len(right), max_overlap)
    for size in range(limit, 9, -1):
        if left.endswith(right[:size]):
            return left + right[size:]
    return f"{left}\n{right}"


class NeighborRetriever:
    def __init__(self, inner: Retriever, lookup: ChunkLookup, window: int = 1) -> None:
        self.inner = inner
        self.lookup = lookup
        self.window = window

    @property
    def name(self) -> str:
        return f"{self.inner.name}+komsu{self.window}"

    def retrieve(
        self, query: str, k: int, document_ids: Sequence[str] | None = None
    ) -> list[ScoredChunk]:
        hits = self.inner.retrieve(query, k, document_ids)
        if not hits or self.window <= 0:
            return hits
        found = {h.chunk.chunk_id for h in hits}
        wanted: list[str] = []
        for hit in hits:
            c = hit.chunk
            for step in range(1, self.window + 1):
                for index in (c.chunk_index - step, c.chunk_index + step):
                    cid = f"{c.document_id}_{index}"
                    if index > 0 and cid not in found and cid not in wanted:
                        wanted.append(cid)
        neighbors = self.lookup.get_chunks(wanted) if wanted else {}
        used: set[str] = set()
        out: list[ScoredChunk] = []
        for hit in hits:
            c = hit.chunk
            text = c.text
            for step in range(1, self.window + 1):
                before = neighbors.get(f"{c.document_id}_{c.chunk_index - step}")
                if before and before.page == c.page and before.chunk_id not in used:
                    text = merge_overlap(before.text, text)
                    used.add(before.chunk_id)
                after = neighbors.get(f"{c.document_id}_{c.chunk_index + step}")
                if after and after.page == c.page and after.chunk_id not in used:
                    text = merge_overlap(text, after.text)
                    used.add(after.chunk_id)
            out.append(ScoredChunk(replace(c, text=text), hit.score))
        return out
