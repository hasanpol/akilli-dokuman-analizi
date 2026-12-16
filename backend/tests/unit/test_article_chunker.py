"""Madde farkındalıklı parçalayıcı (F13.6)."""

import pytest

from app.rag.ingestion import ArticleChunker, RecursiveChunker, build_chunker
from app.rag.types import Page, chunk_title

PAGE_1 = """İKİNCİ BÖLÜM
Ders alma
Ders alma koşulları
MADDE 6 - (1) Öğrenci yaz öğretiminde en fazla üç ders alabilir. Bu sınır bütün birimler için aynıdır.
(2) Daha önce alınan dersler madde 1.3.9.'daki sıraya göre değerlendirilir ve ilan edilir.
Başarı notları
Madde 7: (1) Yaz öğretiminde alınan ders için devam şartı aranır; notlar sisteme girilir.
"""  # noqa: E501
PAGE_2 = """2
(2) Yedinci maddenin ikinci fıkrası bu sayfada sürüyor ve bir önceki maddeye ait olduğu bilinmeli.
GEÇİCİ MADDE 1 – (1) Bu yönergeden önce başlamış öğrencilere eski hükümler uygulanmaya devam eder.
"""


def test_her_madde_kendi_basligiyla_ayri_parca() -> None:
    chunks = ArticleChunker(1200, 100).split([Page(1, PAGE_1), Page(2, PAGE_2)])
    assert [(c.page, c.heading) for c in chunks] == [
        (1, "MADDE 6 – Ders alma koşulları"),
        (1, "Madde 7 – Başarı notları"),
        (2, "Madde 7 – Başarı notları"),  # madde sonraki sayfada sürüyor
        (2, "GEÇİCİ MADDE 1"),
    ]
    assert [c.index for c in chunks] == [1, 2, 3, 4]
    # Kısa bölüm adı tek başına parça olmaz ama metni de kaybolmaz.
    assert chunks[0].text.startswith("İKİNCİ BÖLÜM")


def test_uzun_madde_fikradan_bolunur_ve_basligi_korur() -> None:
    body = "\n".join(f"({i}) " + "Bu fıkra bir kural koyar ve uzundur. " * 6 for i in range(1, 7))
    chunks = ArticleChunker(500, 50).split([Page(1, f"Amaç\nMADDE 1 – {body}")])
    assert len(chunks) > 2
    assert {c.heading for c in chunks} == {"MADDE 1 – Amaç"}
    assert all(len(c.text) <= 500 for c in chunks)


def test_maddesiz_belgede_numarali_baslik_ve_tablo() -> None:
    text = (
        "1.3. Temel İlkeler\n"
        "1.3.1. Çukurova bölgesindeki adayların başvurusu ilan edilen kadroya göre ayrı ayrı\n"
        "değerlendirilir.\n"
        "Tablo 8. Mühendislik Temel Alanı\n"
        "Doçent için alınması gereken asgari puan 240, profesör için 300 olarak belirlenmiştir.\n"
        "BEŞİNCİ BÖLÜM\n"
        "5. TEMEL ALANLAR VE ASGARİ ÖLÇÜTLER\n"
        "Adayların değerlendirmesi Ek 1'de yer alan doçentlik alanlarına göre yapılır; aday.\n"
    )
    headings = [c.heading for c in ArticleChunker().split([Page(1, text)])]
    assert headings == [
        "1.3 Temel İlkeler",  # "1.3.1. Çukurova bölgesindeki …" paragraftır, başlık değil
        "Tablo 8 – Mühendislik Temel Alanı",
        "5. TEMEL ALANLAR VE ASGARİ ÖLÇÜTLER",
    ]


def test_duz_metinde_baslik_bos_kalir_ve_sayfa_numarasi_parca_olmaz() -> None:
    pages = [Page(1, "Toplantı notları\n\nBütçe konuşuldu."), Page(2, " \n 2 \n")]
    chunks = ArticleChunker().split(pages)
    assert [(c.page, c.heading) for c in chunks] == [(1, "")]


def test_parcalayici_ayardan_secilir() -> None:
    assert build_chunker("article", 1200, 100).name == "article-1200-100"
    assert build_chunker("recursive", 500, 50).name == RecursiveChunker().name
    assert build_chunker("article", 1200, 100).uses_titles
    assert not build_chunker("sentence", 500, 50).uses_titles
    with pytest.raises(ValueError, match="Bilinmeyen parçalayıcı"):
        build_chunker("yok", 500, 50)


def test_parca_adi() -> None:
    assert chunk_title("Yaz Yönergesi.pdf", "MADDE 6") == "Yaz Yönergesi | MADDE 6"
    assert chunk_title("rapor.docx", "") == "rapor"
