"""Yürürlükten kaldırılmış belgelerin aramadan çıkarılması (F13.6)."""

from collections.abc import Sequence

from app.rag.retrieval.superseded import SupersededFilter, find_superseded, repeal_clauses
from app.rag.types import ScoredChunk, StoredChunk

NAMES = {
    "yeni": "Öğretim Üyesi Kadrolarına Atama ve Yükseltilme Ölçütleri.pdf",
    "eski": "Öğretim Üyeliğine Yükseltilme ve Atanma Ölçütleri.pdf",
    "sanat": "(Güzel Sanatlar Alanı) Öğretim Üyeliğine Yükseltilme ve Atanma Ölçütleri.pdf",
    "engelli": "Engelli Bireylere Yönelik Eğitim-Öğretim ve Sınav Uygulamaları Yönergesi.pdf",
    "uygulamali": "Uygulamalı Eğitimler Yönergesi.pdf",
}
TEXTS = {
    "yeni": (
        "Senatonun 22/12/2017 tarihli ve 21/05 sayılı kararı ile kabul edilen Çukurova "
        "Üniversitesi Öğretim Üyeliğine Yükseltilme ve\nAtanma Ölçütleri ile 21/06 sayılı kararı "
        "ile kabul edilen Çukurova Üniversitesi Güzel Sanatlar, Tasarım ve Müzik Alanlarında "
        "Öğretim Üyeliğine Yükseltilme ve Atanma Ölçütleri yürürlükten\nkaldırılmıştır."
    ),
    "eski": "Öğretim Üyeliğine Yükseltilme ve Atanma İlkeleri yürürlükten kaldırılmıştır.",
    "sanat": "Bu ölçütler güzel sanatlar alanında uygulanır.",
    # Kendi eski sürümünü kaldırıyor; kelimeleri başka bir belgenin adını da kapsıyor.
    "engelli": (
        "Senato kararı ile kabul edilen Çukurova Üniversitesi Engelli Bireylere Yönelik "
        "Eğitim-Öğretim ve Sınav Uygulamaları Yönergesi yürürlükten kaldırılmıştır."
    ),
    "uygulamali": "Uygulamalı eğitimler bu yönergeye göre yapılır.",
}


def test_kaldirilan_belgeler_bulunur() -> None:
    assert find_superseded(TEXTS, NAMES) == {"eski": {"yeni"}, "sanat": {"yeni"}}


def test_cumle_onceki_cumleyi_icermez() -> None:
    text = "Staj Yönergesi uygulanır. Eski Yönerge yürürlükten kaldırılmıştır. Son."
    assert repeal_clauses(text) == ["Eski Yönerge "]


def test_birbirini_kaldiran_surumler_ayirt_edilemez() -> None:
    names = {"a": "Yaz Öğretimi Yönergesi.pdf", "b": "Yaz Öğretimi Yönergesi (2).pdf"}
    clause = "kabul edilen Yaz Öğretimi Yönergesi yürürlükten kaldırılmıştır."
    assert find_superseded({"a": clause, "b": clause}, names) == {}


class FakeSource:
    def __init__(self) -> None:
        self.reads = 0

    def count(self, document_id: str | None = None) -> int:
        return len(TEXTS)

    def all_chunks(self) -> list[StoredChunk]:
        self.reads += 1
        return [StoredChunk(f"{i}_1", i, NAMES[i], 1, 1, text) for i, text in TEXTS.items()]


class FakeInner:
    name = "dense"

    def __init__(self) -> None:
        self.scope: Sequence[str] | None = None

    def retrieve(
        self, query: str, k: int, document_ids: Sequence[str] | None = None
    ) -> list[ScoredChunk]:
        self.scope = document_ids
        return []


def test_kaldiran_belge_kapsamdaysa_eskisinde_aranmaz() -> None:
    inner, source = FakeInner(), FakeSource()
    retriever = SupersededFilter(inner, source)
    retriever.retrieve("soru", 4, ["eski", "yeni", "engelli"])
    assert inner.scope == ["yeni", "engelli"]
    retriever.retrieve("soru", 4)  # bütün kütüphane
    assert inner.scope == ["yeni", "engelli", "uygulamali"]
    assert source.reads == 1  # kütüphane değişmedikçe yeniden okunmaz


def test_yalniz_eski_belge_secilirse_orada_aranir() -> None:
    inner = FakeInner()
    retriever = SupersededFilter(inner, FakeSource())
    for scope in (["eski"], ["eski", "uygulamali"], []):
        retriever.retrieve("soru", 4, scope)
        assert inner.scope == scope
    assert retriever.name == "dense+yururluk"
