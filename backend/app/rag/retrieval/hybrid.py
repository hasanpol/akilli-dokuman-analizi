"""Hibrit arama: yoğun + BM25 sonuçlarını RRF ile birleştirmek (F2.5 deneyi).

Reciprocal Rank Fusion: her parçanın skoru, listelerdeki sırasından gelir:
    skor = Σ 1 / (rrf_k + sıra)
Skorların ölçeği farklı olduğu (kosinüs ↔ BM25) için skorları değil sıraları birleştirmek
basit ve sağlam bir yöntemdir. rrf_k = 60 literatürdeki yaygın değerdir.
"""

from collections.abc import Sequence

from app.rag.retrieval.base import Retriever
from app.rag.types import ScoredChunk, StoredChunk


def reciprocal_rank_fusion(
    rankings: Sequence[Sequence[ScoredChunk]], rrf_k: int = 60
) -> list[ScoredChunk]:
    scores: dict[str, float] = {}
    chunks: dict[str, StoredChunk] = {}
    for ranking in rankings:
        for rank, hit in enumerate(ranking, start=1):
            key = hit.chunk.chunk_id
            scores[key] = scores.get(key, 0.0) + 1.0 / (rrf_k + rank)
            chunks.setdefault(key, hit.chunk)
    # Eşit skorda ilk listedeki (yoğun arama) sıra korunur: dict ekleme sırası + kararlı sıralama.
    ordered = sorted(scores, key=lambda key: scores[key], reverse=True)
    return [ScoredChunk(chunks[key], scores[key]) for key in ordered]


class HybridRetriever:
    def __init__(
        self, retrievers: Sequence[Retriever], candidates: int = 20, rrf_k: int = 60
    ) -> None:
        self._retrievers = list(retrievers)
        self._candidates = candidates
        self._rrf_k = rrf_k

    @property
    def name(self) -> str:
        parts = "+".join(r.name for r in self._retrievers)
        return f"hybrid({parts},n={self._candidates},rrf={self._rrf_k})"

    def retrieve(
        self, query: str, k: int, document_ids: Sequence[str] | None = None
    ) -> list[ScoredChunk]:
        if k < 1:
            return []
        n = max(k, self._candidates)
        rankings = [r.retrieve(query, n, document_ids) for r in self._retrievers]
        return reciprocal_rank_fusion(rankings, self._rrf_k)[:k]
