"""F14.2: günlük dil sözlüğü, birim uyumsuzluğu, yeniden sıralayıcı ve birleşik arama."""

import json
from collections.abc import Sequence

import httpx

from app.rag.query.glossary import expand_query, term_notes
from app.rag.query.units import is_mismatch, is_unit_specific
from app.rag.retrieval import LlamaReranker, RerankedRetriever
from app.rag.types import ScoredChunk, StoredChunk


def test_sozluk_yalniz_gerekeni_ekler() -> None:
    assert expand_query("Vizeye giremedim").endswith("(ara sınav)")
    assert "yaz öğretimi" in expand_query("Yaz okulunda kaç ders alabilirim?")
    for same in ("Finalist kim?", "Bütün dersler bitti.", "Vizesiz giriş", "Ara sınav (vize) ne?"):
        assert expand_query(same) == same


def test_birim_uyumsuzlugu() -> None:
    dental = "Diş Hekimliği Fakültesi Sınav Yönergesi.pdf"
    assert is_mismatch(dental, "Bütünlemeye girebilir miyim?")
    assert not is_mismatch(dental, "Diş hekimliğinde okuyorum, bütünleme var mı?")
    assert not is_mismatch("Yaz Öğretimi Yönergesi.pdf", "Kaç ders alabilirim?")
    assert is_unit_specific(dental) and not is_unit_specific("Yaz Öğretimi Yönergesi.pdf")


def hit(name: str, index: int, score: float = 1.0) -> ScoredChunk:
    chunk = StoredChunk(f"{name}_{index}", name, f"{name}.pdf", 1, index, f"{name} {index}")
    return ScoredChunk(chunk, score)


class FakeRetriever:
    name = "sahte"

    def __init__(self, hits: list[ScoredChunk]) -> None:
        self.hits = hits
        self.queries: list[str] = []

    def retrieve(
        self, query: str, k: int, document_ids: Sequence[str] | None = None
    ) -> list[ScoredChunk]:
        self.queries.append(query)
        return self.hits[:k]


class FakeReranker:
    def __init__(self, best: str | None) -> None:
        self.best = best

    def scores(self, query: str, documents: Sequence[str]) -> list[float] | None:
        if self.best is None:
            return None
        return [5.0 if self.best in d else -float(i) for i, d in enumerate(documents)]


def test_siralayici_one_alir_yoksa_ilk_sira_kalir() -> None:
    hits = [hit("A", 1), hit("B", 1), hit("C", 1), hit("D", 1)]
    ranked = RerankedRetriever([FakeRetriever(hits)], FakeReranker("B 1")).retrieve("soru", 2)
    assert ranked[0].chunk.document_id == "B" and len(ranked) == 2
    for reranker in (FakeReranker(None), None):
        plain = RerankedRetriever([FakeRetriever(hits)], reranker).retrieve("soru", 4)
        assert [h.chunk.document_id for h in plain] == ["A", "B", "C", "D"]


def test_uyumsuz_birim_geriye_duser_ama_atilmaz() -> None:
    hits = [hit("İlahiyat Fakültesi Yönergesi", 1), hit("Genel Yönetmelik", 1)]
    retriever = RerankedRetriever([FakeRetriever(hits)])
    ranked = retriever.retrieve("Devam zorunluluğu kaç?", 5)
    assert [h.chunk.document_id for h in ranked][0] == "Genel Yönetmelik" and len(ranked) == 2
    asked = retriever.retrieve("İlahiyat hazırlıkta devam zorunluluğu kaç?", 5)
    assert asked[0].chunk.document_id.startswith("İlahiyat")


def test_aday_yoksa_bos() -> None:
    assert RerankedRetriever([FakeRetriever([])]).retrieve("soru", 3) == []


def client(handler: object) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))  # type: ignore[arg-type]


def test_siralayici_istemcisi() -> None:
    seen: list[dict[str, object]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(json.loads(request.content))
        results = [{"index": 1, "relevance_score": 2.5}, {"index": 0, "relevance_score": -1}]
        return httpx.Response(200, json={"results": results})

    reranker = LlamaReranker(lambda: "http://x", client(handler))
    assert reranker.scores("soru", ["a" * 5000, "b"]) == [-1.0, 2.5]
    documents = seen[0]["documents"]
    assert isinstance(documents, list) and len(documents[0]) == 1500  # sunucu sınırını aşmaz


def test_siralayici_yoksa_ya_da_bozulursa_none() -> None:
    broken = client(lambda request: httpx.Response(500))
    assert LlamaReranker(lambda: None).scores("s", ["a"]) is None
    assert LlamaReranker(lambda: "http://x", broken).scores("s", ["a"]) is None


def test_unvan_tanimlari_isteme_eklenir() -> None:
    note = term_notes("ARAŞTIRMA GÖREVLİSİ olarak Teknokent'te çalışabilir miyim?")
    assert note.startswith(
        "Bilgi notu (kaynak numarası yok): Araştırma görevlisi öğretim elemanıdır"
    )
    assert term_notes("Yaz okulunda kaç ders alabilirim?") == ""
