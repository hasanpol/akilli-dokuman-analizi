"""F16: tablo verisi, plan denetimi, dilbilgisi ve hesap (model gerekmez)."""

import contextlib
import datetime as dt
import json
import sqlite3
from collections.abc import Iterator
from typing import Any

import pytest

from app.rag.tables.data import Table, TableInfo, ValueRow, build_table, cell_value, parse_texts
from app.rag.tables.plan import PlanError, parse_plan, plan_grammar, plan_prompt
from app.rag.tables.query import run_plan, show
from app.services.tables import mentions

HEADER = ["No", "Gün", "Hat", "Hata", "Güç"]


def _rows() -> list[ValueRow]:
    """60 satır: Hat A/B sırayla; her 6. satır hatalı (hepsi B hattında); Güç 100, 101 …"""
    rows: list[ValueRow] = [(1, list(HEADER))]
    for i in range(60):
        day = "2026-10-31" if i < 40 else "2026-11-01 08:30:00"
        fault = "İnce çatlak" if i % 6 == 5 else None
        rows.append((i + 2, [f"M{i:04}", day, "AB"[i % 2], fault, 100 + i]))
    return rows


@pytest.fixture
def table() -> Table:
    built = build_table(0, "Üretim", 3, _rows())
    assert built is not None
    return built


@pytest.fixture
def db(table: Table) -> Iterator[sqlite3.Connection]:
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE t0 (satir, c0, c1, c2, c3, c4)")
    connection.executemany(
        "INSERT INTO t0 VALUES (?, ?, ?, ?, ?, ?)", [(n, *values) for n, values in table.rows]
    )
    yield connection
    connection.close()


def ask(db: sqlite3.Connection, info: TableInfo, **raw: Any) -> str:
    plan = parse_plan(json.dumps({"tablo": "Üretim", "filtreler": [], **raw}), [info])
    assert plan is not None
    return run_plan(db, plan).text


# ---------------------------------------------------------------- veri
def test_hucre_degerleri() -> None:
    assert cell_value(dt.datetime(2026, 10, 5)) == "2026-10-05"
    assert cell_value(dt.datetime(2026, 10, 5, 22, 1, 4)) == "2026-10-05 22:01:04"
    assert cell_value(0.15, "0%") == 15
    assert cell_value("  çok  boşluk ") == "çok boşluk"
    assert cell_value("#DIV/0!") is None and cell_value("") is None
    assert cell_value(True) == "Evet"


@pytest.mark.parametrize(
    ("texts", "expected"),
    [
        (["1.234,5", "7", None], [1234.5, 7, None]),
        (["1.250", "3.000"], [1250, 3000]),
        (["1.25", "3"], [1.25, 3]),
        (["007", "012"], ["007", "012"]),  # sıfırla başlayan kod sayı değil
        (["5.10.2026", "15.11.2026 08:30"], ["2026-10-05", "2026-11-15 08:30:00"]),
        (["12", "yok"], ["12", "yok"]),
    ],
)
def test_csv_sutunu_cevrilir(texts: list[str | None], expected: list[Any]) -> None:
    assert parse_texts(texts) == expected


def test_sutun_turleri_ve_ozeti(table: Table) -> None:
    kinds = [c.kind for c in table.info.columns]
    assert kinds == ["metin", "tarih", "metin", "metin", "sayı"]
    no, day, line, fault, power = table.info.columns
    assert no.categories == () and no.examples == ("M0000", "M0001")
    assert (day.low, day.high) == ("2026-10-31", "2026-11-01 08:30:00")
    assert line.categories == ("A", "B")
    assert (fault.categories, fault.empty) == (("İnce çatlak",), 50)
    assert (power.low, power.high) == (100, 159)
    assert TableInfo.from_dict(json.loads(json.dumps(table.info.to_dict()))) == table.info


def test_baslik_ustteki_tablo_adindan_ayrilir() -> None:
    title: ValueRow = (1, ["2026 üretim verisi", None, None, None, None])
    built = build_table(0, "S", 1, [title, *_rows()])
    assert built is not None and [c.name for c in built.info.columns] == HEADER


def test_tablo_olmayan_sayfa_sorgulanmaz() -> None:
    assert build_table(0, "Kısa", 1, _rows()[:10]) is None
    prose: list[ValueRow] = [(i, [f"Açıklama {i}", None, None]) for i in range(1, 50)]
    assert build_table(0, "Açıklama", 1, prose) is None
    # başlığı olan ama yalnız açıklama taşıyan sütun sözlüğü
    glossary: list[ValueRow] = [(1, ["Sütun", "Anlamı"])]
    glossary += [(i, [f"Sütun {i}", f"Açıklaması {i}"]) for i in range(2, 60)]
    assert build_table(0, "Sözlük", 1, glossary) is None


# ---------------------------------------------------------------- plan
def test_dilbilgisi_yalniz_var_olani_yazdirir(table: Table) -> None:
    grammar = plan_grammar([table.info])
    assert '"\\"İnce çatlak\\""' in grammar
    rules = dict(line.split(" ::= ", 1) for line in grammar.splitlines())
    assert "boş" in rules["f0c3"] and "boş" not in rules["f0c2"]  # Hat sütununda boş hücre yok
    # ortalama, en yüksek, en düşük yalnız sayı sütununda
    measures = rules["op0"].split("ortalama", 1)[1]
    assert "Güç" in measures and "Hat" not in measures


def test_istem_onceki_sorulari_ve_sutunlari_tasir(table: Table) -> None:
    prompt = plan_prompt("Peki B hattında?", [table.info], ["A hattında kaç hata var?"])
    user = prompt.messages[-1].content
    assert "Hat (metin; değerler: A, B)" in user
    assert "A hattında kaç hata var?" in user and user.endswith("Soru: Peki B hattında?\nJSON:")


def test_tablo_disi_ve_bozuk_plan(table: Table) -> None:
    infos = [table.info]
    assert parse_plan('{"tablo": null}', infos) is None
    bad: list[dict[str, Any]] = [
        {"tablo": "Yok", "islem": "say"},
        {"tablo": "Üretim", "islem": "sil"},
        {"tablo": "Üretim", "islem": "ortalama", "sutun": "Hat"},
        {"tablo": "Üretim", "islem": "en_dusuk", "sutun": "Gün"},
        {"tablo": "Üretim", "islem": "ortalama", "sutun": "Uydurma"},
        {"tablo": "Üretim", "islem": "oran", "pay": []},
        {
            "tablo": "Üretim",
            "islem": "say",
            "filtreler": [{"sutun": "Güç", "kosul": "büyük", "deger": "çok"}],
        },
        {
            "tablo": "Üretim",
            "islem": "say",
            "filtreler": [{"sutun": "Gün", "kosul": "eşit", "deger": "Ekim"}],
        },
    ]
    for raw in bad:
        with pytest.raises(PlanError):
            parse_plan(json.dumps(raw), infos)
    with pytest.raises(PlanError):
        parse_plan("Bilmiyorum.", infos)
    with pytest.raises(PlanError):  # koşulsuz liste bütün tabloyu döker, cevap değildir
        parse_plan('{"tablo": "Üretim", "islem": "liste", "sutunlar": ["Güç"]}', infos)


def test_gruplu_liste_sayima_cevrilir(db: sqlite3.Connection, table: Table) -> None:
    text = ask(db, table.info, islem="liste", sutunlar=["Gün"], grupla="Gün", sirala="azalan")
    assert text.index("| 31.10.2026 | 40 |") < text.index("| 01.11.2026 | 20 |")
    fault = {"sutun": "Hata", "kosul": "dolu"}
    text = ask(
        db, table.info, islem="liste", sutunlar=["Hata"], filtreler=[fault], sirala="azalan", adet=3
    )
    assert "| İnce çatlak | 10 |" in text or text.startswith("**İnce çatlak**")


# ---------------------------------------------------------------- hesap
def test_sayma_ve_filtreler(db: sqlite3.Connection, table: Table) -> None:
    info = table.info

    def count(*filters: dict[str, Any]) -> str:
        return ask(db, info, islem="say", filtreler=list(filters)).split("**")[1]

    assert count() == "60"
    assert count({"sutun": "Hata", "kosul": "dolu"}) == "10"
    assert count({"sutun": "Hata", "kosul": "boş"}) == "50"
    assert count({"sutun": "Hata", "kosul": "eşit", "deger": "ince ÇATLAK"}) == "10"
    # "olmayan" boş hücreleri de sayar
    assert count({"sutun": "Hata", "kosul": "eşit_değil", "deger": ["İnce çatlak"]}) == "50"
    assert count({"sutun": "Hat", "kosul": "eşit", "deger": ["A", "B"]}) == "60"
    assert count({"sutun": "No", "kosul": "içerir", "deger": "m000"}) == "10"
    assert count({"sutun": "Gün", "kosul": "eşit", "deger": "2026-11-01"}) == "20"
    assert count({"sutun": "Gün", "kosul": "eşit", "deger": "2026-10"}) == "40"
    assert count({"sutun": "Gün", "kosul": "büyük", "deger": "2026-10"}) == "20"
    between = [
        {"sutun": "Güç", "kosul": "büyük_eşit", "deger": 110},
        {"sutun": "Güç", "kosul": "küçük_eşit", "deger": 119},
    ]
    assert count(*between) == "10"
    assert "uyan satır yok" in ask(
        db, info, islem="say", filtreler=[{"sutun": "Güç", "kosul": "büyük", "deger": 999}]
    )


def test_oran_ortalama_ve_gruplama(db: sqlite3.Connection, table: Table) -> None:
    info = table.info
    fault = {"sutun": "Hata", "kosul": "dolu"}
    line_b = {"sutun": "Hat", "kosul": "eşit", "deger": ["B"]}
    text = ask(db, info, islem="oran", pay=[fault], filtreler=[line_b])
    assert text.startswith("**%33,333** (30 satırın 10 tanesi)")
    grouped = ask(db, info, islem="oran", pay=[fault], grupla="Hat")
    assert "| A | 0 | 30 |" in grouped and "| B | 33,333 | 30 |" in grouped
    assert "Ortalama Güç: **129,5**" in ask(db, info, islem="ortalama", sutun="Güç")
    top = ask(db, info, islem="ortalama", sutun="Güç", grupla="Hat", sirala="azalan", adet=1)
    assert top.startswith("**B** (Ortalama Güç: **130**)")
    months = ask(db, info, islem="say", grupla="Gün", donem="ay")
    assert "| 10.2026 | 40 |" in months and "| 11.2026 | 20 |" in months
    # boş hata hücresi "en sık hata" olmaz
    common = ask(db, info, islem="say", grupla="Hata", sirala="azalan", adet=1)
    assert common.startswith("**İnce çatlak** (Satır sayısı: **10**)")
    assert "**2**" in ask(db, info, islem="farkli", sutun="Hat")


def test_liste_ve_en_yuksek_satiri_gosterir(db: sqlite3.Connection, table: Table) -> None:
    info = table.info
    one = {"sutun": "No", "kosul": "eşit", "deger": "M0007"}
    text = ask(db, info, islem="liste", sutunlar=["Güç", "Gün"], filtreler=[one])
    assert "| Satır | No | Güç | Gün |" in text and "| 9 | M0007 | 107 | 31.10.2026 |" in text
    assert "60** satır bulundu, 20 tanesi" in ask(
        db,
        info,
        islem="liste",
        sutunlar=["Güç"],
        filtreler=[{**one, "kosul": "içerir", "deger": "M"}],
    )
    best = ask(db, info, islem="en_yuksek", sutun="Güç")
    assert "**159**" in best and "| 61 | M0059 | 159 |" in best
    assert text.endswith("koşul: No = M0007 (1 satır).* [1]")


def test_en_ustte_esitlik_gizlenmez(db: sqlite3.Connection, table: Table) -> None:
    text = ask(db, table.info, islem="say", grupla="Hat", sirala="azalan", adet=1)
    assert "| A | 30 |" in text and "| B | 30 |" in text


def test_kodun_yaninda_adi_da_yazar() -> None:
    rows: list[ValueRow] = [(1, ["Kod", "Ad", "Hat"])]
    rows += [(i, [f"K{i % 2}", ["Çizik", "Kırık"][i % 2], "AB"[i % 3 % 2]]) for i in range(2, 60)]
    built = build_table(0, "Üretim", 1, rows)
    assert built is not None
    with contextlib.closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE t0 (satir, c0, c1, c2)")
        db.executemany("INSERT INTO t0 VALUES (?, ?, ?, ?)", [(n, *v) for n, v in built.rows])
        assert "| K0 (Çizik) | 29 |" in ask(db, built.info, islem="say", grupla="Kod")
        assert "| A | " in ask(db, built.info, islem="say", grupla="Hat")  # birebir değil


def test_turkce_sayi_yazimi() -> None:
    assert show(41570) == "41.570"
    assert show(550.0967) == "550,097"
    assert show(1234.5) == "1.234,5"
    assert show(100.0) == "100"
    assert show("2026-10-26 08:30:00") == "26.10.2026 08:30:00"
    assert show(None) == "–"


# ---------------------------------------------------------------- hangi soru tabloya gider?
def test_karisik_kapsamda_yalniz_tablonun_sozcukleri(table: Table) -> None:
    assert mentions("M0031 kaç güç vermiş?", table.info)  # kayıt numarası
    assert mentions("Hangi hatta en çok çatlak hatası var?", table.info)
    assert not mentions("Yıllık izin süresi kaç gündür?", table.info)
    assert not mentions("Azami öğrenim süresi ne kadar?", table.info)
