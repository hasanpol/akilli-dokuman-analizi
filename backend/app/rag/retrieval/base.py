"""Arama arayüzleri.

`Retriever`: servisler ve değerlendirme betikleri yalnız bunu bilir; yoğun, sözcük ya da
hibrit arama aynı biçimde çağrılır. `VectorIndex`: aramanın vektör deposundan beklediği tek
şey. `storage.VectorStore` bunu sağlar; testlerde sahte bir dizin verilebilir.
"""

from collections.abc import Sequence
from typing import Protocol

from app.rag.types import ScoredChunk, StoredChunk


class VectorMatch(Protocol):
    @property
    def chunk(self) -> StoredChunk: ...

    @property
    def distance(self) -> float: ...


class VectorIndex(Protocol):
    def query(
        self, embedding: Sequence[float], k: int, document_ids: Sequence[str] | None = None
    ) -> Sequence[VectorMatch]: ...


class ChunkSource(Protocol):
    """Sözcük aramasının dizin kurmak için okuduğu parça kaynağı."""

    def count(self, document_id: str | None = None) -> int: ...

    def all_chunks(self) -> list[StoredChunk]: ...


class EmbeddingSource(Protocol):
    """MMR'nin aday parçaların vektörlerini okuduğu kaynak."""

    def get_embeddings(self, chunk_ids: Sequence[str]) -> dict[str, list[float]]: ...


class Retriever(Protocol):
    @property
    def name(self) -> str:
        """Yöntemin kısa adı; deney kayıtlarına yazılır (ör. "dense")."""
        ...

    def retrieve(
        self, query: str, k: int, document_ids: Sequence[str] | None = None
    ) -> list[ScoredChunk]:
        """En iyi k parça, en iyiden kötüye.

        document_ids: None → bütün kütüphane; liste → yalnız o dokümanlar; boş liste → sonuç yok.
        """
        ...
