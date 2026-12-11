"""Devam sorusu birleştirme: v1 ile birebir davranış."""

from app.rag.query import build_search_query, is_followup


def test_baglanti_kelimesi_algilanir() -> None:
    assert is_followup("Peki bunun cezası ne?")
    assert is_followup("BUNU kim yapar?")  # büyük harf
    assert not is_followup("İşveren risk değerlendirmesi yapmak zorunda mı?")
    assert not is_followup("Bunlarca")  # kelimenin parçası sayılmaz


def test_devam_sorusu_son_iki_soruyla_birlesir() -> None:
    previous = ["Soru bir?", "Soru iki?", "Soru üç?"]
    assert build_search_query(previous, "Peki bunun cezası ne?") == (
        "Soru iki? Soru üç? Peki bunun cezası ne?"
    )


def test_konu_degisince_aynen_aranir() -> None:
    assert build_search_query(["Önceki?"], "Embedding nedir?") == "Embedding nedir?"


def test_gecmis_yoksa_soru_aynen() -> None:
    assert build_search_query([], "Peki bu ne?") == "Peki bu ne?"


def test_v1_fonksiyonuyla_ayni_sonuc() -> None:
    """v1 `arama_sorusu_birlestir`'in mantığı (Kod/rag.py) burada elle yeniden kuruldu."""
    cases = [
        (["A?"], "Bu neden önemli?"),
        (["A?", "B?"], "Ayrıca ne gerekir?"),
        (["A?", "B?", "C?"], "Diğeri ne?"),
        (["A?"], "Yeni konu nedir?"),
    ]
    expected = [
        "A? Bu neden önemli?",
        "A? B? Ayrıca ne gerekir?",
        "B? C? Diğeri ne?",
        "Yeni konu nedir?",
    ]
    assert [build_search_query(p, q) for p, q in cases] == expected


def test_v2a_ek_baglanti_kelimeleri() -> None:
    from app.rag.query import RULES

    assert not is_followup("Ya işveren yapmazsa?")  # v1'de "ya" yok
    assert is_followup("Ya işveren yapmazsa?", RULES["v2a"])
    assert is_followup("Onlarla ne yapılır?", RULES["v2a"])


def test_v2_kisa_soru_kurali_konu_degisimini_de_birlestirir() -> None:
    """F2.7'de reddedilme sebebi: "Embedding nedir?" (2 kelime) konu değişimi de birleşiyor."""
    from app.rag.query import V2_RULE

    assert is_followup("Kaç gün?", V2_RULE)
    assert is_followup("Embedding nedir?", V2_RULE)
    assert build_search_query(["İşveren ne yapar?"], "Embedding nedir?", V2_RULE) == (
        "İşveren ne yapar? Embedding nedir?"
    )


def test_buyuk_i_ile_yazilmis_baglanti_kelimesi() -> None:
    # v1 str.lower() "İkincisi"ni "i̇kincisi" yapıp kaçırıyordu; Türkçe küçük harf düzeltir.
    assert is_followup("İkincisi nedir?")
