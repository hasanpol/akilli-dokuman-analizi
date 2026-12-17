"""F2.4 kapısı ve F2.6 yapılandırması: arama sonuçlarının regresyon testleri.

v1 ayarlarıyla (dense) arama, v1 ölçümünü birebir yeniden üretir.

v1 (eval/results/v1/olcumler/baseline.csv): Recall@1/2/4/6/8 = 0,72 / 0,91 / 0,95 / 0,96 / 0,98.
Ollama güncellemesinden sonra (R14) aynı ortamda v1 de 0,70 / 0,89 / 0,95 / 0,96 / 0,98 veriyor
(`eval/results/f8_v1_ayni_ortam.md`); beklenen değerler F11.8'de bu ölçüme göre güncellendi.
F14.1'de embedding CPU'ya alındı; CPU'da Recall@1 yeniden 0,72
(F8'deki `f8_dense_cpu` koşusuyla aynı).
Bu test bozulursa arama hattında v1 davranışını değiştiren bir şey olmuş demektir.
"""

import pytest

from eval.runners.retrieval import parse_args, run


@pytest.fixture(autouse=True)
def cpu_embedding(monkeypatch: pytest.MonkeyPatch) -> None:
    """Beklenen sayılar CPU'da ölçüldü; GPU'da yuvarlama farkı bir sorunun sırasını değiştiriyor."""
    monkeypatch.setenv("ADA_EMBED_BULK_GPU", "false")


@pytest.mark.ollama
def test_v1_arama_sonuclari_aynen_uretilir() -> None:
    summary = run(parse_args(["--label", "parity-test", "--no-save", "--retriever", "dense"]))
    assert summary["parca_sayisi"] == 186
    assert [summary[f"recall@{k}"] for k in (1, 2, 4, 6, 8)] == [
        "0,72", "0,89", "0,95", "0,96", "0,98",
    ]  # fmt: skip
    assert summary["bulunamayan@k"] == "2 43 57"


@pytest.mark.ollama
def test_v2_arama_yapilandirmasi() -> None:
    """Hibrit arama (PLAN K-18; F3.7'den beri varsayılan değil, K-20): F2.5'te ölçülen sonuç."""
    summary = run(parse_args(["--label", "v2-test", "--no-save", "--retriever", "hybrid"]))
    assert summary["arama"] == "hybrid(dense+bm25-stem5,n=10,rrf=60)"
    assert [summary[f"recall@{k}"] for k in (1, 2, 4, 6, 8)] == [
        "0,72", "0,91", "0,96", "0,96", "1,0",
    ]  # fmt: skip
    assert summary["bulunamayan@k"] == "2 57"


@pytest.mark.ollama
def test_devam_sorulari_arama_duzeyi() -> None:
    """F2.7: v1 birleştirme kuralı + hibrit arama → 10/10, kontrol soruları birleşmiyor.

    Arama yöntemi açıkça veriliyor: F3.7'de (K-20) varsayılan yeniden dense oldu; dense ile
    sonuç 9/10 (F2.7 ölçümüyle aynı) ve aşağıda o da sabitleniyor.
    """
    from eval.runners import followup

    hybrid = followup.run(
        followup.parse_args(
            ["--label", "devam-test", "--retriever", "hybrid", "--followup", "v1", "--no-save"]
        )
    )
    assert hybrid["devam_bulundu@4"] == "10/10"
    assert hybrid["kontrol_ihlali"] == "0/2"
    dense = followup.run(
        followup.parse_args(
            ["--label", "devam-test", "--retriever", "dense", "--followup", "v1", "--no-save"]
        )
    )
    assert dense["devam_bulundu@4"] == "9/10"
    assert dense["kontrol_ihlali"] == "0/2"
