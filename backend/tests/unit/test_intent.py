"""F10.6: özet niyeti kuralı. Değerlendirme setlerindeki hiçbir soruyu yakalamamalı (kapı)."""

import csv

import pytest

from app.core.config import PROJECT_ROOT
from app.rag.query.intent import is_summary_request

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
    caught = [q for q in questions if is_summary_request(q)]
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
