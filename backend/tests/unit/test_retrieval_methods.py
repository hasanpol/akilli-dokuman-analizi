"""F2.5 arama yöntemleri: BM25, RRF, MMR, fabrika; parçalayıcı ön ayarları."""

from collections.abc import Sequence
from dataclasses import dataclass

import pytest

from app.core.config import Settings
from app.rag.ingestion.chunker import CHUNKER_PRESETS, RecursiveChunker
from app.rag.retrieval import (
    BM25Index,
    BM25Retriever,
    DenseRetriever,
    HybridRetriever,
    MMRRetriever,
    build_retriever,
    reciprocal_rank_fusion,
    tokenize,
    turkish_lower,
)
from app.rag.types import Page, ScoredChunk, StoredChunk


def chunk(i: int, text: str, doc: str = "d") -> StoredChunk:
    return StoredChunk(f"{doc}_{i}", doc, f"{doc}.pdf", 1, i, text)


CORPUS = [
    chunk(1, "İşveren, çalışanların sağlık ve güvenliğini sağlamakla yükümlüdür."),
    chunk(2, "Bu Kanun hükümleri c) Ev hizmetleri hakkında uygulanmaz."),
    chunk(3, "İşyeri hekimi ve iş güvenliği uzmanı görevlendirilir."),
    chunk(4, "Risk değerlendirmesi yapılır.", doc="e"),
]


@dataclass(frozen=True)
class Match:
    chunk: StoredChunk
    distance: float


class FakeStore:
    """VectorIndex + ChunkSource + EmbeddingSource taklidi (2 boyutlu birim vektörler)."""

    def __init__(self) -> None:
        self.vectors = {
            "d_1": [0.98, 0.199],
            "d_2": [0.97, 0.243],  # d_1'in neredeyse aynısı (iç çarpım 0,999)
            "d_3": [0.0, 1.0],
            "e_4": [0.9, -0.436],  # soruya yakın ama d_1'den farklı
        }

    def count(self, document_id: str | None = None) -> int:
        return len(CORPUS)

    def all_chunks(self) -> list[StoredChunk]:
        return list(CORPUS)

    def get_embeddings(self, chunk_ids: Sequence[str]) -> dict[str, list[float]]:
        return {cid: self.vectors[cid] for cid in chunk_ids}

    def get_chunks(self, chunk_ids: Sequence[str]) -> dict[str, StoredChunk]:
        return {c.chunk_id: c for c in CORPUS if c.chunk_id in chunk_ids}

    def query(
        self, embedding: Sequence[float], k: int, document_ids: Sequence[str] | None = None
    ) -> list[Match]:
        def dist(c: StoredChunk) -> float:
            v = self.vectors[c.chunk_id]
            return sum((a - b) ** 2 for a, b in zip(v, embedding, strict=True))

        pool = [c for c in CORPUS if document_ids is None or c.document_id in document_ids]
        return [Match(c, dist(c)) for c in sorted(pool, key=dist)[:k]]


class FakeEmbedder:
    name = "fake"

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return [[1.0, 0.0] for _ in texts]

    def embed_query(self, text: str) -> list[float]:
        return [1.0, 0.0]


def test_turkce_kucuk_harf() -> None:
    assert turkish_lower("IŞIK İŞVEREN") == "ışık işveren"
    assert tokenize("İşverenin, işverene!", stem=5) == ["işver", "işver"]
    assert tokenize("Ev hizmetleri") == ["ev", "hizmetleri"]


def test_bm25_nadir_kelimeyi_one_cikarir() -> None:
    hits = BM25Retriever(FakeStore()).retrieve("ev hizmetleri", 2)
    assert hits[0].chunk.chunk_id == "d_2"
    assert all(h.score > 0 for h in hits)


def test_bm25_kok_kirpma_ekleri_yakalar() -> None:
    assert BM25Index(CORPUS, stem=0).scores("hizmetlerine")[1] == 0.0  # ≠ "hizmetleri"
    no_stem = BM25Retriever(FakeStore(), stem=0).retrieve("hizmetlerine", 3)
    assert no_stem == []
    stemmed = BM25Retriever(FakeStore(), stem=5).retrieve("hizmetlerine", 3)
    assert [h.chunk.chunk_id for h in stemmed] == ["d_2"]


def test_bm25_kapsam_suzgeci() -> None:
    retriever = BM25Retriever(FakeStore())
    assert retriever.retrieve("risk değerlendirmesi", 3, ["d"]) == []
    assert [h.chunk.chunk_id for h in retriever.retrieve("risk", 3, ["e"])] == ["e_4"]
    assert retriever.retrieve("risk", 3, []) == []


def test_rrf_iki_listede_gecen_one_gecer() -> None:
    a = [ScoredChunk(CORPUS[0], 0.9), ScoredChunk(CORPUS[1], 0.8)]
    b = [ScoredChunk(CORPUS[1], 7.0), ScoredChunk(CORPUS[2], 3.0)]
    fused = reciprocal_rank_fusion([a, b], rrf_k=60)
    assert [h.chunk.chunk_id for h in fused] == ["d_2", "d_1", "d_3"]
    assert fused[0].score == pytest.approx(1 / 62 + 1 / 61)


def test_rrf_esitlikte_ilk_liste_sirasi() -> None:
    a = [ScoredChunk(CORPUS[0], 0.9)]
    b = [ScoredChunk(CORPUS[2], 5.0)]
    assert [h.chunk.chunk_id for h in reciprocal_rank_fusion([a, b])] == ["d_1", "d_3"]


def test_hibrit_k_kadar_dondurur() -> None:
    store = FakeStore()
    hybrid = HybridRetriever(
        [DenseRetriever(store, FakeEmbedder()), BM25Retriever(store)], candidates=3
    )
    hits = hybrid.retrieve("ev hizmetleri", 2)
    assert len(hits) == 2
    assert {h.chunk.chunk_id for h in hits} == {"d_1", "d_2"}


def test_mmr_tekrari_asagi_iter() -> None:
    store = FakeStore()
    dense = DenseRetriever(store, FakeEmbedder()).retrieve("soru", 2)
    assert [h.chunk.chunk_id for h in dense] == ["d_1", "d_2"]  # ikisi neredeyse aynı
    mmr = MMRRetriever(store, store, FakeEmbedder(), candidates=4, lambda_=0.5)
    assert [h.chunk.chunk_id for h in mmr.retrieve("soru", 2)] == ["d_1", "e_4"]


@pytest.mark.parametrize(
    ("retriever", "name_part"),
    [("dense", "dense"), ("bm25", "bm25"), ("hybrid", "hybrid"), ("mmr", "mmr")],
)
def test_fabrika(retriever: str, name_part: str) -> None:
    settings = Settings(retriever=retriever)
    assert name_part in build_retriever(settings, FakeStore(), FakeEmbedder()).name


def test_fabrika_bilinmeyen() -> None:
    with pytest.raises(ValueError):
        build_retriever(Settings(retriever="yok"), FakeStore(), FakeEmbedder())


def test_parcalayici_on_ayarlari() -> None:
    text = (
        "Başlık \nMADDE 5 – (1) Birinci fıkra metni burada. \n"
        "a) Birinci bent. \nb) İkinci bent. \n \nSonraki madde \nMADDE 6 – (1) Metin."
    )
    pages = [Page(1, text)]
    v1 = RecursiveChunker(60, 0, "recursive")
    structure = RecursiveChunker(60, 0, "structure")
    assert v1.name == "recursive-60-0"  # v1 adı değişmez (index_version)
    assert structure.name == "structure-60-0"
    pieces = [c.text for c in structure.split(pages)]
    assert any(p.startswith("a) Birinci bent.") for p in pieces)
    assert set(CHUNKER_PRESETS) == {"recursive", "sentence", "structure"}
    with pytest.raises(ValueError):
        RecursiveChunker(500, 50, "bilinmeyen")
