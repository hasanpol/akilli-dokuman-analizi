"""F3.5: "yok" tespiti, atıf ayrıştırma, cevap durumu."""

import pytest

from app.rag.generation import is_not_found, parse_citations, postprocess


@pytest.mark.parametrize(
    "answer",
    [
        "Bu bilgi dokümanda yok.",
        "**Bu bilgi dokümanda yok.**",
        "Dokümanda bu bilgi yok.",
        "Dokümanda bilgi yok.",
        "**Dokümanda açıkça geçmediği için:** *Dokümanda bilgi yok.*",  # v1 3B #46
        "BU BİLGİ DOKÜMANDA YOK.",
        "Bu bilgi dokumanda yok.",
        "Kaynaklarda bu konuda bir bilgi bulunmuyor.",
        "Bu konuda dokümanda herhangi bir bilgi yer almamaktadır.",
        "Parçalarda işverenin cezası belirtilmemiş.",
        "Bu bilgi kaynaklarda geçmiyor.",
        "Bu soru verilen kaynaklarla cevaplanmamıştır.",  # BİLGE (F0.6)
        "Dokümanda yok.\nBaşka bir şey sorabilirsiniz.",
    ],
)
def test_not_found_detected(answer: str) -> None:
    assert is_not_found(answer)


@pytest.mark.parametrize(
    "answer",
    [
        "Ceza 1000 TL'dir. [2]",
        "Parçalarda işverenin cezası belirtilmiş: 1000 TL.",  # olumlu "belirtilmiş"
        "Dokümanda geçtiği gibi süre 3 gündür.",
        "Dokümanda yer alan bilgiye göre süre 3 gündür.",
        # Cevap önce verilmiş, sona "yok" eklenmiş (v1 3B #26): bilgi verdiği için cevap.
        "Dört temsilci görevlendirilir. 2500 çalışan için sayı yok. Bu bilgi dokümanda yok.",
        # Çekinceli cevaplar (v1 8B #12, #7)
        "Bu bilgi dokümanda açıkça geçmiyor, ancak ücreti ve hakları saklıdır.",
        "Bu bilgi dokümanda yok. Ancak Sayfa 4'te maliyet çalışana yansıtılamaz deniyor.",
        "",
    ],
)
def test_not_found_not_detected(answer: str) -> None:
    assert not is_not_found(answer)


def test_citations() -> None:
    assert parse_citations("a [1][3] b [2, 4] c [1-3] d [3]") == [1, 3, 2, 4]
    assert parse_citations("[Sayfa 3] metin") == []
    assert parse_citations("yok") == []


def test_postprocess_statuses() -> None:
    answered = postprocess("  Ceza 1000 TL. [2] [7]  ", source_count=4)
    assert answered.status == "answered"
    assert answered.text == "Ceza 1000 TL. [2] [7]"
    assert answered.citations == [2]
    assert answered.invalid_citations == [7]
    assert postprocess("Bu bilgi dokümanda yok.", 4).status == "not_found"
    assert postprocess("", 4).status == "not_found"
    assert postprocess("Ceza 1000", 4, stopped=True).status == "stopped"
    assert postprocess("Bu bilgi dokümanda yok.", 4, stopped=True).status == "stopped"
    assert postprocess("yarım", 4, stopped=True, failed=True).status == "error"
