"""F2.4 kapısı: v1 ayarlarıyla arama, v1 ölçümünü birebir yeniden üretir.

v1 (eval/results/v1/olcumler/baseline.csv): Recall@1/2/4/6/8 = 0,72 / 0,91 / 0,95 / 0,96 / 0,98.
Bu test bozulursa arama hattında v1 davranışını değiştiren bir şey olmuş demektir.
"""

import pytest

from eval.runners.retrieval import parse_args, run


@pytest.mark.ollama
def test_v1_arama_sonuclari_aynen_uretilir() -> None:
    summary = run(parse_args(["--label", "parity-test", "--no-save"]))
    assert summary["parca_sayisi"] == 186
    assert [summary[f"recall@{k}"] for k in (1, 2, 4, 6, 8)] == [
        "0,72", "0,91", "0,95", "0,96", "0,98",
    ]  # fmt: skip
    assert summary["bulunamayan@k"] == "2 43 57"
