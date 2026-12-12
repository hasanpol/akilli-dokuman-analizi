"""eval/runners/generation.py: otomatik etiketler ve özet (model çağırmadan)."""

from pathlib import Path

import pytest

from app.services.chat import DoneOut, MetaEvent
from eval.common import QaItem, write_csv
from eval.runners import generation
from eval.runners.generation import _SCORE, HEADER, _row, summarize


def item(no: str, category: str, expected: str = "", evidence: str = "") -> QaItem:
    return QaItem(
        no, "a.pdf", category, [], "Soru?", expected, evidence, [evidence] if evidence else []
    )


def meta(text: str = "Ceza 1000 TL olarak uygulanır.") -> MetaEvent:
    source = {"n": 1, "filename": "a.pdf", "page": 3, "text": text}
    return MetaEvent("Soru?", [source], "ministral-3b", "rag_chat@v2b")


def done(status: str = "answered", citations: list[int] | None = None) -> DoneOut:
    metrics = {"ttft_ms": 400.4, "llm_ttft_ms": 250.0, "total_ms": 1200.0,
               "completion_tokens": 20, "stop_reason": "stop"}  # fmt: skip
    return DoneOut(1, status, citations or [], [], metrics)


def as_dict(row: list[object]) -> dict[str, object]:
    return dict(zip(HEADER, row, strict=True))


def test_row_answered() -> None:
    row = as_dict(_row(item("1", "sayi", "1000 TL", "Ceza 1000 TL"), "Ceza 1.000 TL. [1]",
                       meta(), done(citations=[1]), 4))  # fmt: skip
    assert row["kanit_kaynakta"] == "evet"
    assert row["yok_dedi"] == "hayır"
    assert row["sayi_eslesme"] == "evet"
    assert row["atiflar"] == "1"
    assert row["puan"] == ""  # hakeme kalır
    assert row["ttft_ms"] == "400"


def test_row_auto_scores() -> None:
    wrong_no = as_dict(_row(item("2", "basit", "x", "Ceza"), "Bu bilgi dokümanda yok.", meta(),
                            done("not_found"), 4))  # fmt: skip
    assert wrong_no["puan"] == "0" and wrong_no["yok_dedi"] == "evet"
    right_no = as_dict(_row(item("3", "yok"), "Bu bilgi dokümanda yok.", meta(), done(), 4))
    assert right_no["puan"] == "2" and right_no["kanit_kaynakta"] == ""
    missed_no = as_dict(_row(item("4", "yok"), "Uydurma cevap.", meta(), done(), 4))
    assert missed_no["puan"] == "0"


@pytest.mark.parametrize(
    ("text", "score"), [("Puan: 2", "2"), ("**Puan:** 1", "1"), ("Puan : 0\n", "0")]
)
def test_judge_score_parse(text: str, score: str | None) -> None:
    found = _SCORE.search(text)
    assert (found.group(1) if found else None) == score


def test_summarize(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(generation, "RUNS_DIR", tmp_path)
    rows = [
        _row(item("1", "basit", "a b", "Ceza"), "a b [1]", meta(), done(citations=[1]), 4),
        _row(item("2", "sayi", "1000 TL", "Ceza"), "Bu bilgi dokümanda yok.", meta(), done(), 4),
        _row(item("3", "yok"), "Bu bilgi dokümanda yok.", meta(), done(), 4),
    ]
    rows[0][HEADER.index("puan")] = "2"
    write_csv(tmp_path / "x.csv", HEADER, rows)
    summary = summarize("x")
    assert summary["puan"] == "2/4"
    assert summary["yok_dogru"] == "1/1"
    assert summary["yanlis_yok"] == "1/2"
    assert summary["atifli_cevap"] == "1/1"
    assert summary["durmayan"] == 0
    assert summary["kanit_kaynakta"] == "2/2"
