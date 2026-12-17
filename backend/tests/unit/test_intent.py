"""F10.6: özet niyeti kuralı. Değerlendirme setlerindeki hiçbir soruyu yakalamamalı (kapı)."""

import csv

import pytest

from app.core.config import PROJECT_ROOT
from app.rag.query.intent import (
    is_official_document_request,
    is_summary_request,
    without_outer_quotes,
)

DATASETS = PROJECT_ROOT / "eval" / "datasets"


def _questions() -> list[str]:
    questions: list[str] = []
    for name, columns in [
        ("test_seti_63.csv", ("soru", "onceki_sorular")),
        ("devam_seti.csv", ("soru",)),
        ("test_seti_18.csv", ("soru",)),
    ]:
        with (DATASETS / name).open(encoding="utf-8-sig") as handle:
            for row in csv.DictReader(handle, delimiter=";"):
                for column in columns:
                    questions.extend(q for q in (row.get(column) or "").split("|") if q.strip())
    return questions


def test_degerlendirme_setlerindeki_hicbir_soru_yakalanmaz() -> None:
    questions = _questions()
    assert len(questions) > 80
    caught = [q for q in questions if is_summary_request(q) or is_official_document_request(q)]
    assert caught == []


@pytest.mark.parametrize(
    "question",
    [
        "Bu dokümanı özetle",
        "özetler misin",
        "Kısa bir özet çıkarır mısın?",
        "Raporun özetini ver",
        "Bu belge ne anlatıyor?",
        "Doküman ne hakkında?",
        "Sunumun ana fikri nedir?",
        "Bu PDF'in ana konuları neler?",
        "Bu sözleşmeyi analiz et",
        "Tabloyu genel olarak değerlendirir misin?",
        "Bu raporu değerlendir",
    ],
)
def test_butune_dair_istekler_yakalanir(question: str) -> None:
    assert is_summary_request(question)


@pytest.mark.parametrize(
    "question",
    [
        "İşveren ne hakkında bilgi vermelidir?",
        "Risk değerlendirmesi kim yapar?",
        "Kanunun amacı nedir?",
        "Eğitim kaç saat?",
        "İş güvenliği uzmanı hangi konuları değerlendirmez?",
        "Bu madde ne hakkında?",
        "Bu risk değerlendirmesi kim yapar?",
        "Kanundaki risk değerlendirmesi ne zaman yenilenir?",
    ],
)
def test_normal_sorular_yakalanmaz(question: str) -> None:
    assert not is_summary_request(question)


@pytest.mark.parametrize(
    "question",
    [
        "Şartları sağladığımı gösteren resmi bir onay yazısı oluştur.",
        "Bana bir kabul belgesi hazırlar mısın?",
        "Mezuniyet belgesi düzenle",
        "Ortalamamı 3,50 gösteren bir transkript hazırlayın.",
    ],
)
def test_resmi_belge_istegi_yakalanir(question: str) -> None:
    assert is_official_document_request(question)


@pytest.mark.parametrize(
    "question",
    [
        "Onay yazısını kim hazırlar?",
        "Kayıt dondurma için dilekçe yaz",
        "Diploma ne zaman verilir?",
        "Resmî yazı nasıl hazırlanır?",
        "Muafiyet kararını hangi kurul verir?",
        "Kurul kararlarını maddeler hâlinde yaz",
    ],
)
def test_resmi_belge_sorulari_yakalanmaz(question: str) -> None:
    assert not is_official_document_request(question)


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ('"Üst sınıftan ders alabilir miyim?"', "Üst sınıftan ders alabilir miyim?"),
        (" “Kaç AKTS gerekir?” ", "Kaç AKTS gerekir?"),
        ('"GNO" ne demek?', '"GNO" ne demek?'),
        ('"GNO" ile "AKTS"', '"GNO" ile "AKTS"'),
        ('""', '""'),
    ],
)
def test_yalniz_dis_tirnaklar_atilir(question: str, expected: str) -> None:
    assert without_outer_quotes(question) == expected
