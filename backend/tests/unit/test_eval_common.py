"""eval/common.py: CSV yardımcıları (geçici klasörde)."""

from pathlib import Path

from eval.common import append_experiment, comma, load_qa_set, read_csv
from eval.runners.retrieval import format_ranks


def test_deney_kaydi_yeni_sutunla_genisler(tmp_path: Path) -> None:
    path = tmp_path / "experiments.csv"
    append_experiment({"etiket": "a", "recall@4": "0,95"}, path)
    append_experiment({"etiket": "b", "recall@4": "0,96", "mrr": "0,830"}, path)
    rows = read_csv(path)
    assert list(rows[0].keys()) == ["etiket", "recall@4", "mrr"]
    assert [r["etiket"] for r in rows] == ["a", "b"]
    assert rows[0]["mrr"] == ""
    assert path.read_bytes().startswith(b"\xef\xbb\xbf")  # Excel için UTF-8 BOM


def test_ondalik_virgul_ve_sira_bicimi() -> None:
    assert comma(0.8125) == "0,81"
    assert comma(None) == ""
    assert format_ranks([1, None, 3]) == "1, -, 3"


def test_63_soruluk_set_okunur() -> None:
    items = load_qa_set()
    assert len(items) == 63
    assert sum(i.category != "yok" for i in items) == 57
    devam = [i for i in items if i.category == "devam"]
    assert devam and all(i.previous_questions for i in devam)
