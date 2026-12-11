"""Yoğun (dense) arama: soru vektörüne en yakın parçalar. v1'deki `similarity_search` ile aynı.

Chroma mesafe döndürür (küçük = yakın). Arayüzde ve kayıtlarda anlaşılır olsun diye bunu
kosinüs benzerliğine çeviriyoruz (büyük = iyi). embeddinggemma vektörleri birim uzunlukta
(F2.2'de ölçüldü: |v| = 1,0000), bu yüzden çeviri kesin:
  - l2:     Chroma kare mesafe verir, d = 2 - 2·cos  →  cos = 1 - d/2
  - cosine: d = 1 - cos                               →  cos = 1 - d
  - ip:     d = 1 - v·w (birim vektörde = 1 - cos)    →  cos = 1 - d
"""

from collections.abc import Sequence

from app.rag.embedding import Embedder
from app.rag.retrieval.base import VectorIndex
from app.rag.types import ScoredChunk


def distance_to_similarity(distance: float, space: str) -> float:
    if space == "l2":
        return 1.0 - distance / 2.0
    if space in {"cosine", "ip"}:
        return 1.0 - distance
    raise ValueError(f"Bilinmeyen mesafe türü: {space!r}")


class DenseRetriever:
    def __init__(self, index: VectorIndex, embedder: Embedder, space: str = "l2") -> None:
        distance_to_similarity(0.0, space)  # geçersiz tür hemen hata versin
        self._index = index
        self._embedder = embedder
        self._space = space

    @property
    def name(self) -> str:
        return "dense"

    def retrieve(
        self, query: str, k: int, document_ids: Sequence[str] | None = None
    ) -> list[ScoredChunk]:
        if k < 1 or (document_ids is not None and len(document_ids) == 0):
            return []
        embedding = self._embedder.embed_query(query)
        matches = self._index.query(embedding, k, document_ids)
        return [
            ScoredChunk(m.chunk, distance_to_similarity(m.distance, self._space)) for m in matches
        ]
