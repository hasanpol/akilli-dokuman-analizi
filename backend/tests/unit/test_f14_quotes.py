"""Alıntı denetimi (F14.5): yanlış kaynak numarası ve uydurulmuş alıntı."""

import pytest

from app.rag.generation.quotes import CitationRewriter, check_quotes

SOURCES = {
    1: "MADDE 5 (1) Öğrenci bir yaz döneminde en fazla üç ders alabilir.",
    2: "MADDE 5 (5) Lisans eğitimi süresince toplamda en fazla altı ders alınabilir.",
    3: "Ay: Haziran · Bölge: Adana · Ürün: Dizüstü · Adet: 31 · Tutar (TL): 961000",
}


def test_dogru_alinti_degismez() -> None:
    rule = '[2] "Lisans eğitimi süresince ... en fazla altı ders alınabilir."'
    check = check_quotes(rule, SOURCES)
    assert (check.rule, check.renumber, check.invented) == (rule, {}, [])


def test_yanlis_numara_gercek_kaynagina_tasinir() -> None:
    check = check_quotes('[1] "(5) Lisans eğitimi süresince toplamda en fazla altı ders"', SOURCES)
    assert check.rule.startswith("[2] ") and check.renumber == {1: (2,)}


def test_numaranin_dogru_alintisi_da_varsa_ikisi_de_gosterilir() -> None:
    rule = (
        '[1] "Öğrenci bir yaz döneminde en fazla üç ders alabilir."\n'
        '[1] "Lisans eğitimi süresince toplamda en fazla altı ders alınabilir."'
    )
    check = check_quotes(rule, SOURCES)
    assert check.renumber == {1: (1, 2)}
    assert [line[:3] for line in check.rule.splitlines()] == ["[1]", "[2]"]


def test_tabloda_olmayan_satir_uydurma_sayilir() -> None:
    row = "Ay: Temmuz · Bölge: Adana · Ürün: Dizüstü · Adet: 39 · Tutar (TL): 1209000"
    assert check_quotes(f'[3] "{row}"', SOURCES).invented == [row]
    changed = "Ay: Temmuz · Bölge: Adana · Ürün: Dizüstü · Adet: 31 · Tutar (TL): 961000"
    check = check_quotes(f'[3] "{changed}"', SOURCES)  # tek kelime farklı
    assert (check.invented, check.unknown, check.all_invented) == ([changed], ["temmuz"], True)
    assert check_quotes('[1] "Öğrenci her ay rektörlüğe dilekçe verir."', SOURCES).invented


def test_kaynaksiz_ve_tek_kelimelik_alinti_denetlenmez() -> None:
    assert check_quotes('[1] "Evet"', SOURCES).invented == []
    assert check_quotes('[1] "Öğrenci üç ders alır."', {}).invented == []


@pytest.mark.parametrize("size", [1, 2, 3, 50])
def test_akan_cevapta_numara_degisir(size: int) -> None:
    text = "En çok üç ders [1]. Toplam altı [1, 2]. Not [a] ve [3]."
    rewriter = CitationRewriter({1: (1, 2), 3: (5,)})
    parts = [rewriter.feed(text[i : i + size]) for i in range(0, len(text), size)]
    result = "".join(parts) + rewriter.finish()
    assert result == "En çok üç ders [1][2]. Toplam altı [1][2]. Not [a] ve [5]."


def test_yarim_kalan_numara_kaybolmaz() -> None:
    rewriter = CitationRewriter({1: (2,)})
    assert rewriter.feed("Sonuç [1") == "Sonuç " and rewriter.finish() == "[1"
