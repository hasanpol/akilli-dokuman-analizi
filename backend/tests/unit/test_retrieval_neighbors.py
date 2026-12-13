"""Komşu parça genişletmesi (F11.7a)."""

from collections.abc import Sequence

from app.core.config import Settings
from app.rag.retrieval import build_retriever
from app.rag.retrieval.neighbors import NeighborRetriever, merge_overlap
from app.rag.types import ScoredChunk, StoredChunk


def chunk(i: int, text: str, page: int = 1, doc: str = "d") -> StoredChunk:
    return StoredChunk(f"{doc}_{i}", doc, f"{doc}.pdf", page, i, text)


CHUNKS = {
    c.chunk_id: c
    for c in [
        chunk(1, "Birinci parça. Ortak uzun bir kuyruk metni"),
        chunk(2, "Ortak uzun bir kuyruk metni ve ikinci parçanın gövdesi."),
        chunk(3, "Üçüncü parça aynı sayfada."),
        chunk(4, "Dördüncü parça başka sayfada.", page=2),
    ]
}


class FakeInner:
    name = "dense"

    def __init__(self, ids: list[str]) -> None:
        self.ids = ids

    def retrieve(
        self, query: str, k: int, document_ids: Sequence[str] | None = None
    ) -> list[ScoredChunk]:
        return [ScoredChunk(CHUNKS[cid], 1.0 - n / 10) for n, cid in enumerate(self.ids)]


class FakeLookup:
    def __init__(self) -> None:
        self.asked: list[str] = []

    def get_chunks(self, chunk_ids: Sequence[str]) -> dict[str, StoredChunk]:
        self.asked.extend(chunk_ids)
        return {cid: CHUNKS[cid] for cid in chunk_ids if cid in CHUNKS}


def test_ortusme_bir_kez_yazilir() -> None:
    merged = merge_overlap(CHUNKS["d_1"].text, CHUNKS["d_2"].text)
    assert merged == "Birinci parça. Ortak uzun bir kuyruk metni ve ikinci parçanın gövdesi."
    assert merge_overlap("abc", "xyz") == "abc\nxyz"


def test_komsular_eklenir_sira_ve_skor_degismez() -> None:
    retriever = NeighborRetriever(FakeInner(["d_2"]), FakeLookup())
    hits = retriever.retrieve("soru", 4)
    assert [h.chunk.chunk_id for h in hits] == ["d_2"]
    assert hits[0].score == 1.0
    text = hits[0].chunk.text
    assert text.startswith("Birinci parça.") and text.endswith("Üçüncü parça aynı sayfada.")
    assert text.count("Ortak uzun bir kuyruk metni") == 1
    assert retriever.name == "dense+komsu1"


def test_baska_sayfa_ve_bulunan_parca_eklenmez() -> None:
    lookup = FakeLookup()
    hits = NeighborRetriever(FakeInner(["d_3", "d_2"]), lookup).retrieve("soru", 4)
    by_id = {h.chunk.chunk_id: h.chunk.text for h in hits}
    assert "Dördüncü" not in by_id["d_3"]  # sayfa 2
    assert "Üçüncü" not in by_id["d_2"]  # zaten sonuçlarda
    assert "d_2" not in lookup.asked and "d_3" not in lookup.asked


def test_ayar_kapaliysa_sarmalanmaz() -> None:
    from tests.unit.test_retrieval_methods import FakeEmbedder, FakeStore

    assert build_retriever(Settings(), FakeStore(), FakeEmbedder()).name == "dense"
    wrapped = build_retriever(Settings(context_neighbors=1), FakeStore(), FakeEmbedder())
    assert wrapped.name == "dense+komsu1"
