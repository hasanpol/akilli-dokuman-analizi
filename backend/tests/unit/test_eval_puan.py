"""Mevzuat testi puanlaması (F13.5): soru ayrımı, kaynak denetimi, özet."""

from typing import Any

from eval.runners.puan import (
    choose_held_out,
    evidence_given,
    group_of,
    result_name,
    summary_lines,
)


def _turn(*sources: tuple[str, int, str]) -> dict[str, Any]:
    return {"sources": [{"filename": f, "page": p, "text": t} for f, p, t in sources]}


def test_held_out_is_stable_proportional_and_skips_seen() -> None:
    ids = [f"P{i:02d}" for i in range(1, 21)] + [f"MT{i:02d}" for i in range(1, 11)]
    chosen = choose_held_out(ids, seen={"P01", "MT01"})
    assert chosen == choose_held_out(reversed(ids), seen={"P01", "MT01"})
    assert [group_of(i) for i in chosen].count("P") == 6
    assert [group_of(i) for i in chosen].count("MT") == 3
    assert not {"P01", "MT01"} & set(chosen)


def test_evidence_given_levels() -> None:
    quotes = [
        {"dosya": "A", "sayfa": 2, "alinti": "en az 3.00"},
        {"dosya": "B", "sayfa": 5, "alinti": "on iş günü"},
    ]
    reference = {"kaynaklar": quotes}
    first, second = ("A.pdf", 2, "GNO en az\n3.00 olmalı"), ("B.pdf", 5, "ilk on iş günü")
    assert evidence_given(reference, [_turn(first), _turn(second)]) == "tam"
    assert evidence_given(reference, [_turn(first)]) == "kismi"
    assert evidence_given(reference, [_turn(("A.pdf", 2, "başka madde"))]) == "sayfa"
    assert evidence_given(reference, [_turn(("C.pdf", 1, "başka"))]) == "yok"
    assert evidence_given({"kaynaklar": []}, [_turn(first)]) == "-"


def test_result_thresholds() -> None:
    assert [result_name(s) for s in (80, 79, 40, 39)] == [
        "Başarılı", "Kısmen başarılı", "Kısmen başarılı", "Başarısız",
    ]  # fmt: skip


def test_summary_counts_groups_and_lost_points() -> None:
    scores = {
        "P01": {"puan": 100, "hata": ""},
        "P02": {"puan": 0, "hata": "yanlis_yok"},
        "R01": {"puan": 50, "hata": "eksik"},
    }
    text = "\n".join(summary_lines("deneme", scores, {"P01": "tam", "P02": "yok", "R01": "yok"}))
    assert "| P | 2 | 50.0 | 1 | 0 | 1 |" in text
    assert "| **Toplam** | 3 | 50.0 | 1 | 1 | 1 |" in text
    assert "| Cevap belgede var, 'yok' dedi | 1 | 100 |" in text
    assert "| yok | 2 | 25.0 |" in text
