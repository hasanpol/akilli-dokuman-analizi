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


# ---------------------------------------------------------------- üretim ölçütleri (F3.7)
def test_token_f1() -> None:
    from eval.metrics import token_f1

    assert token_f1("Ev hizmetleri kapsam dışıdır.", "ev hizmetleri kapsam dışıdır") == 1.0
    assert token_f1("İŞVEREN", "işveren") == 1.0  # Türkçe büyük İ
    assert token_f1("", "x") == 0.0
    assert token_f1("a b", "a c") == pytest.approx(0.5)


def test_numbers_match() -> None:
    from eval.metrics import numbers_match

    assert numbers_match("Ceza 1.000 TL ve 3 gün.", "1000 TL, 3 gün") is True
    assert numbers_match("Ceza 2.000 TL.", "1000 TL") is False
    assert numbers_match("Hayır.", "Hayır, kapsam dışı") is None
    assert numbers_match("yüzde 0,5", "%0,5") is True


def test_cohen_kappa() -> None:
    from eval.metrics import cohen_kappa

    assert cohen_kappa([0, 1, 2, 2], [0, 1, 2, 2]) == 1.0
    # Wikipedia örneği (iki sınıf): po = 0,7, pe = 0,5 → κ = 0,4
    a = [1] * 20 + [1] * 5 + [0] * 10 + [0] * 15
    b = [1] * 20 + [0] * 5 + [1] * 10 + [0] * 15
    assert cohen_kappa(a, b, labels=(0, 1)) == pytest.approx(0.4)
    # Ağırlıklı: 0↔2 yanlışlığı 0↔1'den çok cezalandırılır
    near = cohen_kappa([0, 1, 2, 2, 0], [1, 1, 2, 2, 0], weights="quadratic")
    far = cohen_kappa([0, 1, 2, 2, 0], [2, 1, 2, 2, 0], weights="quadratic")
    assert near > far
    with pytest.raises(ValueError):
        cohen_kappa([], [])
