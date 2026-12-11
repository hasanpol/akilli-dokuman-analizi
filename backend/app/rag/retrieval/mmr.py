"""MMR (Maximal Marginal Relevance): alakalı ama birbirinin tekrarı olmayan parçalar (F2.5).

Yoğun aramanın ilk `candidates` adayı arasından, her adımda şu skoru en büyük olanı seçer:
    λ · benzerlik(soru, parça) − (1 − λ) · max benzerlik(parça, seçilmiş parçalar)
Vektörler birim uzunlukta olduğundan benzerlik = iç çarpım (kosinüs).
"""

from collections.abc import Sequence

from app.rag.embedding import Embedder
from app.rag.retrieval.base import EmbeddingSource, VectorIndex
from app.rag.retrieval.dense import DenseRetriever
from app.rag.types import ScoredChunk


def _dot(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


class MMRRetriever:
    def __init__(
        self,
        index: VectorIndex,
        vectors: EmbeddingSource,
        embedder: Embedder,
        space: str = "l2",
        candidates: int = 20,
        lambda_: float = 0.7,
    ) -> None:
        self._dense = DenseRetriever(index, embedder, space)
        self._vectors = vectors
        self._candidates = candidates
        self._lambda = lambda_

    @property
    def name(self) -> str:
        return f"mmr(n={self._candidates},l={self._lambda})"

    def retrieve(
        self, query: str, k: int, document_ids: Sequence[str] | None = None
    ) -> list[ScoredChunk]:
        pool = self._dense.retrieve(query, max(k, self._candidates), document_ids)
        if len(pool) <= 1:
            return pool[:k]
        vectors = self._vectors.get_embeddings([h.chunk.chunk_id for h in pool])
        selected: list[ScoredChunk] = []
        remaining = list(pool)
        while remaining and len(selected) < k:
            best = max(
                remaining,
                key=lambda h: (
                    self._lambda * h.score
                    - (1 - self._lambda)
                    * max(
                        (
                            _dot(vectors[h.chunk.chunk_id], vectors[s.chunk.chunk_id])
                            for s in selected
                        ),
                        default=0.0,
                    )
                ),
            )
            selected.append(best)
            remaining.remove(best)
        return selected
