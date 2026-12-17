"""Yeniden sıralamalı arama (F14.2): uygulamanın varsayılan arama yöntemi.

    soru → günlük dil sözlüğü → dense ilk 40 + BM25 ilk 40 → RRF ile 50 aday
         → çapraz kodlayıcı → birleşik puan → en iyi k parça

Birleşik puan üç sinyalden oluşur (82 geliştirme sorusunda ölçüldü, PLAN K-45):
  1. Sıra: ilk aramadaki ve yeniden sıralamadaki yeri (ikincisi iki kat ağırlıklı).
  2. Birim: belge yalnız bir fakülteyi ya da grubu ilgilendiriyor ve soru ondan söz etmiyorsa
     puan 0,6 ile çarpılır.
  3. Belge: aynı belgeden birkaç iyi parça çıktıysa o belge konuyla ilgilidir; parçaları küçük
     bir ek puan alır.
Sıralayıcı çalışmıyorsa 1. sinyalin yalnız ilk yarısı kullanılır.
"""

from collections.abc import Sequence

from app.rag.query.glossary import expand_query
from app.rag.query.units import is_mismatch
from app.rag.retrieval.base import Retriever
from app.rag.retrieval.hybrid import reciprocal_rank_fusion
from app.rag.retrieval.reranker import Reranker
from app.rag.types import ScoredChunk

PER_METHOD = 40  # her yöntemden alınan aday
CANDIDATES = 50  # sıralayıcıya giden aday
RANK_K = 20  # 1 / (RANK_K + sıra)
RERANK_WEIGHT = 2.0
UNIT_PENALTY = 0.6
DOCUMENT_WEIGHT = 0.2
DOCUMENT_TOP = 3  # belge puanına giren parça sayısı


def retrieve_merged(
    retriever: Retriever, queries: Sequence[str], k: int, scope: Sequence[str] | None = None
) -> list[ScoredChunk]:
    """Bir ya da birkaç arama metninin sonucu; birden çoksa sıralar RRF ile birleşir."""
    rankings = [retriever.retrieve(query, k, scope) for query in queries]
    if len(rankings) == 1:
        return rankings[0]
    return reciprocal_rank_fusion(rankings, rrf_k=10)[:k]


class RerankedRetriever:
    def __init__(self, retrievers: Sequence[Retriever], reranker: Reranker | None = None) -> None:
        self._retrievers = list(retrievers)
        self._reranker = reranker

    @property
    def name(self) -> str:
        return f"rerank({'+'.join(r.name for r in self._retrievers)},n={CANDIDATES})"

    def retrieve(
        self, query: str, k: int, document_ids: Sequence[str] | None = None
    ) -> list[ScoredChunk]:
        if k < 1:
            return []
        expanded = expand_query(query)
        rankings = [r.retrieve(expanded, PER_METHOD, document_ids) for r in self._retrievers]
        candidates = reciprocal_rank_fusion(rankings)[:CANDIDATES]
        if not candidates:
            return []
        texts = [f"{hit.chunk.title}\n{hit.chunk.text}" for hit in candidates]
        rerank = self._reranker.scores(expanded, texts) if self._reranker is not None else None
        base = self._base_scores(query, candidates, rerank)

        by_document: dict[str, list[float]] = {}
        for index in sorted(range(len(candidates)), key=lambda i: -base[i]):
            by_document.setdefault(candidates[index].chunk.document_id, []).append(base[index])
        support = {doc: sum(scores[:DOCUMENT_TOP]) for doc, scores in by_document.items()}
        best_score, best_support = max(base), max(support.values())
        final = [
            ScoredChunk(
                hit.chunk,
                score / best_score
                + DOCUMENT_WEIGHT * support[hit.chunk.document_id] / best_support,
            )
            for hit, score in zip(candidates, base, strict=True)
        ]
        return sorted(final, key=lambda hit: hit.score, reverse=True)[:k]

    @staticmethod
    def _base_scores(
        query: str, candidates: Sequence[ScoredChunk], rerank: list[float] | None
    ) -> list[float]:
        scores = [1.0 / (RANK_K + rank) for rank in range(1, len(candidates) + 1)]
        if rerank is not None:
            order = sorted(range(len(candidates)), key=lambda i: -rerank[i])
            for rank, index in enumerate(order, start=1):
                scores[index] += RERANK_WEIGHT / (RANK_K + rank)
        return [
            score * (UNIT_PENALTY if is_mismatch(hit.chunk.filename, query) else 1.0)
            for score, hit in zip(scores, candidates, strict=True)
        ]
