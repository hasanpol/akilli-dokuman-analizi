"""eval/metrics.py: v1 ölçüm tanımlarıyla aynı mı?"""

import pytest

from eval.metrics import (
    RetrievedText,
    evidence_ranks,
    found_within,
    mean_reciprocal_rank,
    question_rank,
    recall_at,
)

RETRIEVED = [
    RetrievedText("a.pdf", "Birinci parça:\nişveren   yükümlüdür."),
    RetrievedText("b.pdf", "Kanıt cümlesi burada."),
    RetrievedText("a.pdf", "Kanıt cümlesi burada. Ve devamı."),
    RetrievedText("a.pdf", "Ceza üç bin TL."),
]


def test_bosluklar_ve_satir_sonlari_onemsiz() -> None:
    assert evidence_ranks(["işveren yükümlüdür"], "a.pdf", RETRIEVED) == [1]


def test_yanlis_dokumandaki_eslesme_sayilmaz() -> None:
    assert evidence_ranks(["Kanıt cümlesi"], "a.pdf", RETRIEVED) == [3]


def test_bulunamayan_kanit_none() -> None:
    assert evidence_ranks(["olmayan"], "a.pdf", RETRIEVED) == [None]


def test_coklu_kanitta_hepsi_gerekir() -> None:
    ranks = evidence_ranks(["işveren", "üç bin"], "a.pdf", RETRIEVED)
    assert ranks == [1, 4]
    assert question_rank(ranks) == 4
    assert not found_within(ranks, 2)
    assert found_within(ranks, 4)
    assert question_rank([1, None]) is None


def test_recall_ve_mrr() -> None:
    all_ranks: list[list[int | None]] = [[1], [2], [None], [1, 4]]
    assert recall_at(all_ranks, 1) == 0.25
    assert recall_at(all_ranks, 4) == 0.75
    assert mean_reciprocal_rank(all_ranks) == pytest.approx((1 + 0.5 + 0 + 0.25) / 4)
    assert recall_at([], 4) is None
