"""Yoğun arama birim testleri (sahte dizin ve embedder ile)."""

from collections.abc import Sequence
from dataclasses import dataclass

import pytest

from app.rag.retrieval import DenseRetriever, distance_to_similarity
from app.rag.types import StoredChunk


@dataclass(frozen=True)
class Match:
    chunk: StoredChunk
    distance: float


def chunk(i: int) -> StoredChunk:
    return StoredChunk(f"d_{i}", "d", "d.pdf", 1, i, f"metin {i}")


class FakeIndex:
    def __init__(self) -> None:
        self.calls: list[tuple[int, list[str] | None]] = []

    def query(
        self, embedding: Sequence[float], k: int, document_ids: Sequence[str] | None = None
    ) -> list[Match]:
        self.calls.append((k, list(document_ids) if document_ids is not None else None))
        return [Match(chunk(i), 0.1 * i) for i in range(1, k + 1)]


class FakeEmbedder:
    name = "fake"

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return [[1.0] for _ in texts]

    def embed_query(self, text: str) -> list[float]:
        return [1.0]


def test_sira_korunur_ve_skor_benzerlik() -> None:
    hits = DenseRetriever(FakeIndex(), FakeEmbedder()).retrieve("soru", 3)
    assert [h.chunk.chunk_index for h in hits] == [1, 2, 3]
    assert [round(h.score, 2) for h in hits] == [0.95, 0.9, 0.85]


def test_kapsam_iletilir_bos_kapsam_aramaz() -> None:
    index = FakeIndex()
    retriever = DenseRetriever(index, FakeEmbedder())
    retriever.retrieve("soru", 2, ["a", "b"])
    assert retriever.retrieve("soru", 2, []) == []
    assert index.calls == [(2, ["a", "b"])]


@pytest.mark.parametrize(
    ("distance", "space", "expected"),
    [(0.0, "l2", 1.0), (2.0, "l2", 0.0), (4.0, "l2", -1.0), (0.25, "cosine", 0.75), (1, "ip", 0)],
)
def test_mesafe_benzerlik_cevirisi(distance: float, space: str, expected: float) -> None:
    assert distance_to_similarity(distance, space) == pytest.approx(expected)


def test_bilinmeyen_mesafe() -> None:
    with pytest.raises(ValueError):
        DenseRetriever(FakeIndex(), FakeEmbedder(), space="manhattan")
