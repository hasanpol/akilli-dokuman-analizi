"""Sorudan hesap planı (F16.3): model yalnız işlem, sütun ve filtre seçer.

Çıktı, tablonun sütunlarından üretilen GBNF dilbilgisiyle sınırlıdır: olmayan sütun, listede
olmayan kategori ya da metin sütununda ortalama YAZILAMAZ. Ollama dilbilgisini yok sayar; bu
yüzden çıktı `parse_plan` ile ayrıca denetlenir, uymayan plan `PlanError` olur ve soru olağan
aramaya gider. Tabloyla ilgisiz soruda model {"tablo": null} yazar.
"""

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

from app.llm.base import ChatPrompt, messages
from app.rag.tables.data import Column, TableInfo, describe

PLAN_VERSION = "table_plan@v1"
MEASURES = ("ortalama", "toplam", "en_yuksek", "en_dusuk")
OPERATIONS = ("say", "oran", "farkli", "liste", *MEASURES)
COMPARISONS = ("eşit", "eşit_değil", "büyük", "büyük_eşit", "küçük", "küçük_eşit")
PERIODS = ("gün", "ay", "yıl", "saat")
MAX_SCHEMA_CHARS = 5000
_DATE_VALUE = re.compile(r"\d{4}(?:-\d{2}(?:-\d{2})?)?")

SYSTEM = """Bir tabloya sorulan soruyu, hesabı yapacak programın anlayacağı JSON planına çevirirsin.
Hesabı sen yapmazsın, cevabı yazmazsın.

İşlemler:
- "say": koşula uyan satır sayısı (kaç tane, kaç adet, en sık, en çok görülen).
- "oran": yüzde. "pay" aranan durumdur, "filtreler" yüzdenin hangi satırlar içinde alınacağıdır.
- "ortalama", "toplam", "en_yuksek", "en_dusuk": bir sayı sütunu üzerinde.
- "farkli": bir sütunda kaç değişik değer olduğu.
- "liste": satırların kendisi; "sutunlar" sorulan bilgidir. Tek bir kaydın değeri sorulunca da bu.

Kurallar:
- "filtreler" yalnız soruda açıkça geçen koşullardır. Soruda olmayan koşul ekleme.
- "Hangi …", "… göre", "her …" sorularında o sütunu "grupla"ya yaz. "En çok/en yüksek hangisi"
  için "sirala": "azalan", "adet": 1; "en az/en düşük hangisi" için "artan", 1.
- Bir şeyin hem kodu hem adı ayrı sütunlardaysa ad sütununa göre grupla.
- "… olmayan" için "eşit_değil", "… ile … arası" için iki koşul (büyük_eşit ve küçük_eşit) yaz.
- "grupla" bir tarih sütunuysa "donem" seç: gün, ay, yıl ya da saat.
- Bir sütunun dolu olması bir olayın varlığını gösteriyorsa (ör. arıza kodu) "dolu" koşulunu kullan;
  olayın olmadığı satırlar (ör. arızasız) için "boş".
- Miktar, adet ya da üretim sorulup böyle bir sayı sütunu yoksa her satır bir adettir: "say".
- Tarihi YYYY-AA-GG, ayı YYYY-AA yaz; yılı sütunun aralığından al.
- Soru tablodaki satırlarla hesaplanamıyorsa (tanım, açıklama, neden, yorum, kural, başka konu)
  yalnız {"tablo": null} yaz.

Örnekler (başka bir tablo: Fiş No, Tarih, Şehir, Ürün, Tutar (TL), İade Nedeni):
"Kaç satış iade edilmiş?" → {"tablo": "Satış", "islem": "say", "filtreler": [{"sutun": "İade Nedeni", "kosul": "dolu"}], "grupla": null, "sirala": "yok", "adet": null}
"En çok hangi üründen satılmış?" → {"tablo": "Satış", "islem": "say", "filtreler": [], "grupla": "Ürün", "sirala": "azalan", "adet": 1}
"Adana'da iade oranı nedir?" → {"tablo": "Satış", "islem": "oran", "pay": [{"sutun": "İade Nedeni", "kosul": "dolu"}], "filtreler": [{"sutun": "Şehir", "kosul": "eşit", "deger": ["Adana"]}], "grupla": null, "sirala": "yok", "adet": null}
"Mart ayında aylık değil günlük ortalama tutarlar?" → {"tablo": "Satış", "islem": "ortalama", "sutun": "Tutar (TL)", "filtreler": [{"sutun": "Tarih", "kosul": "eşit", "deger": "2025-03"}], "grupla": "Tarih", "donem": "gün", "sirala": "yok", "adet": null}
"F-204 numaralı fişin tutarı?" → {"tablo": "Satış", "islem": "liste", "sutunlar": ["Tutar (TL)"], "filtreler": [{"sutun": "Fiş No", "kosul": "eşit", "deger": "F-204"}], "grupla": null, "sirala": "yok", "adet": null}
"Adana dışında, tutarı 100 ile 250 TL arasında kaç satış var?" → {"tablo": "Satış", "islem": "say", "filtreler": [{"sutun": "Şehir", "kosul": "eşit_değil", "deger": ["Adana"]}, {"sutun": "Tutar (TL)", "kosul": "büyük_eşit", "deger": 100}, {"sutun": "Tutar (TL)", "kosul": "küçük_eşit", "deger": 250}], "grupla": null, "sirala": "yok", "adet": null}
"İade politikası nedir?" → {"tablo": null}"""  # noqa: E501


class PlanError(ValueError):
    """Modelin planı tabloya uymuyor."""


@dataclass(frozen=True)
class Filter:
    column: int
    condition: str  # COMPARISONS | içerir | boş | dolu
    values: tuple[str | int | float, ...] = ()


@dataclass(frozen=True)
class Plan:
    table: TableInfo
    operation: str
    column: int | None = None
    columns: tuple[int, ...] = ()  # liste
    share: tuple[Filter, ...] = ()  # oran: pay
    filters: tuple[Filter, ...] = ()
    group: int | None = None
    period: str | None = None
    order: str = "yok"
    limit: int | None = None
    raw: dict[str, Any] = field(default_factory=dict, compare=False)


# ---------------------------------------------------------------- istem
def schema_text(tables: Sequence[TableInfo]) -> str:
    def render(tables: Sequence[TableInfo], short: bool) -> str:
        blocks = []
        for t in tables:
            lines = [f"- {f'{c.name} ({c.kind})' if short else describe(c)}" for c in t.columns]
            blocks.append(f'Tablo "{t.name}", {t.row_count} satır. Sütunlar:\n' + "\n".join(lines))
        return "\n\n".join(blocks)

    full = render(tables, short=False)
    return full if len(full) <= MAX_SCHEMA_CHARS else render(tables, short=True)


def plan_prompt(
    question: str, tables: Sequence[TableInfo], previous: Sequence[str] = ()
) -> ChatPrompt:
    parts = [schema_text(tables)]
    if previous:
        parts.append(
            "Önceki sorular (yalnız son soru bunlara dayanıyorsa kullan):\n"
            + "\n".join(f"- {q[:300]}" for q in previous)
        )
    parts.append(f"Soru: {question}\nJSON:")
    return messages(("system", SYSTEM), ("user", "\n\n".join(parts)))


# ---------------------------------------------------------------- dilbilgisi
def _lit(text: str) -> str:
    """GBNF dizgisi: metnin kendisi."""
    return json.dumps(text, ensure_ascii=False)


def _json_lit(text: str) -> str:
    """GBNF dizgisi: metnin JSON'daki tırnaklı hâli."""
    return _lit(json.dumps(text, ensure_ascii=False))


def _any(options: Sequence[str]) -> str:
    return "(" + " | ".join(options) + ")"


def _filter_rule(column: Column) -> str:
    head = _lit('{"sutun": ') + " " + _json_lit(column.name) + " " + _lit(', "kosul": ')
    blank = _any([_json_lit("boş"), _json_lit("dolu")]) + ' "}"'
    deger = _lit(', "deger": ')
    if column.categories:
        value = _any([_json_lit(v) for v in column.categories])
        compare = (
            _any([_json_lit("eşit"), _json_lit("eşit_değil")])
            + f' {deger} "[" {value} (", " {value})* "]" "}}"'
        )
    elif column.kind == "metin":
        ops = _any([_json_lit(o) for o in ("eşit", "eşit_değil", "içerir")])
        compare = f'{ops} {deger} string "}}"'
    else:
        kind = "number" if column.kind == "sayı" else "date"
        compare = f'{_any([_json_lit(o) for o in COMPARISONS])} {deger} {kind} "}}"'
    # Boş hücresi olmayan sütunda "boş/dolu" anlamsızdır; model yine de yazıp takılıyordu.
    return f"{head} ({blank} | {compare})" if column.empty else f"{head} {compare}"


def plan_grammar(tables: Sequence[TableInfo]) -> str:
    rules = [
        "root ::= "
        + " | ".join([_lit('{"tablo": null}'), *(f"plan{i}" for i in range(len(tables)))]),
        'string ::= "\\"" [^"\\\\\\n]{1,80} "\\""',
        'number ::= "-"? [0-9]{1,12} ("." [0-9]{1,6})?',
        'date ::= "\\"" [0-9]{4} ("-" [0-9]{2} ("-" [0-9]{2})?)? "\\""',
        "tail ::= "
        + _lit(', "sirala": ')
        + " "
        + _any([_json_lit(o) for o in ("azalan", "artan", "yok")])
        + " "
        + _lit(', "adet": ')
        + ' ("null" | [1-9] [0-9]?) "}"',
        "period ::= " + _any([_json_lit(p) for p in PERIODS]),
    ]
    for i, t in enumerate(tables):
        cols = t.columns
        rules.append(f"col{i} ::= " + " | ".join(_json_lit(c.name) for c in cols))
        rules += [f"f{i}c{j} ::= {_filter_rule(c)}" for j, c in enumerate(cols)]
        rules.append(f"f{i} ::= " + " | ".join(f"f{i}c{j}" for j in range(len(cols))))
        sutun = _lit(', "sutun": ')
        ops = [
            _json_lit("say"),
            f"{_json_lit('oran')} {_lit(', ' + chr(34) + 'pay' + chr(34) + ': [')} "
            f'f{i} (", " f{i}){{0,2}} "]"',
            f"{_json_lit('farkli')} {sutun} col{i}",
            f"{_json_lit('liste')} {_lit(', ' + chr(34) + 'sutunlar' + chr(34) + ': [')} "
            f'col{i} (", " col{i}){{0,5}} "]"',
        ]
        numeric = [_json_lit(c.name) for c in cols if c.kind == "sayı"]
        if numeric:
            measures = _any([_json_lit(m) for m in MEASURES])
            ops.append(f"{measures} {sutun} {_any(numeric)}")
        rules.append(f"op{i} ::= " + " | ".join(ops))
        plain = [_json_lit(c.name) for c in cols if c.kind != "tarih"]
        dates = [_json_lit(c.name) for c in cols if c.kind == "tarih"]
        groups = ['"null"', *plain]
        if dates:
            groups.append(f"{_any(dates)} {_lit(', ' + chr(34) + 'donem' + chr(34) + ': ')} period")
        rules.append(f"group{i} ::= " + " | ".join(groups))
        rules.append(
            f"plan{i} ::= {_lit('{' + chr(34) + 'tablo' + chr(34) + ': ')} {_json_lit(t.name)} "
            f"{_lit(', ' + chr(34) + 'islem' + chr(34) + ': ')} op{i} "
            f"{_lit(', ' + chr(34) + 'filtreler' + chr(34) + ': [')} "
            f'(f{i} (", " f{i}){{0,4}})? "]" '
            f"{_lit(', ' + chr(34) + 'grupla' + chr(34) + ': ')} group{i} tail"
        )
    return "\n".join(rules)


# ---------------------------------------------------------------- okuma ve denetim
def parse_plan(text: str, tables: Sequence[TableInfo]) -> Plan | None:
    """Modelin yazdığı JSON → plan. {"tablo": null} için None, uymayan çıktı için PlanError."""
    match = re.search(r"\{.*\}", text, re.S)
    try:
        raw = json.loads(match.group(0)) if match else None
    except json.JSONDecodeError as exc:
        raise PlanError(f"JSON okunamadı: {exc}") from exc
    if not isinstance(raw, dict):
        raise PlanError("JSON nesnesi yok")
    if raw.get("tablo") is None:
        return None
    table = next((t for t in tables if t.name == raw["tablo"]), None)
    if table is None:
        raise PlanError(f"tablo yok: {raw['tablo']!r}")
    operation = raw.get("islem")
    if operation not in OPERATIONS:
        raise PlanError(f"işlem yok: {operation!r}")
    listed = raw.get("sutunlar") or []
    if operation == "liste" and raw.get("adet") and raw.get("sirala") == "azalan":
        repeated = [c.name for c in table.columns if c.categories]
        if len(listed) == 1 and listed[0] in repeated:
            # "En çok görülen üç hata": kategoriler sayılır, satırlar alfabeye göre dizilmez.
            raw = {**raw, "grupla": listed[0]}
            operation = "say"
    if operation == "liste" and not raw.get("filtreler"):
        if raw.get("grupla") is not None:
            operation = (
                "say"  # "en fazla üretim yapılan üç gün": gruplar listelenir, satırlar değil
            )
        elif not raw.get("adet"):
            raise PlanError("koşulsuz liste: soru satırlarla ilgili değil")
    names = {c.name: i for i, c in enumerate(table.columns)}

    def column(name: Any) -> int:
        if not isinstance(name, str) or name not in names:
            raise PlanError(f"sütun yok: {name!r}")
        return names[name]

    def filters(key: str) -> tuple[Filter, ...]:
        items = raw.get(key) or []
        if not isinstance(items, list) or not all(isinstance(f, dict) for f in items):
            raise PlanError(f"{key} okunamadı")
        read = (_read_filter(f, column(f.get("sutun")), table) for f in items)
        return tuple(dict.fromkeys(read))  # yinelenen koşul bir kez

    target = column(raw.get("sutun")) if operation in ("farkli", *MEASURES) else None
    # Tarihte de kapalı: "üretim en düşük hangi gün?" sorusunda model en eski günü seçiyordu.
    if target is not None and operation in MEASURES and table.columns[target].kind != "sayı":
        raise PlanError(f"{operation} bu sütunda hesaplanamaz: {table.columns[target].name}")
    share = filters("pay") if operation == "oran" else ()
    if operation == "oran" and not share:
        raise PlanError("oranın payı yok")
    group = column(raw["grupla"]) if raw.get("grupla") is not None else None
    period = None
    if group is not None and table.columns[group].kind == "tarih":
        period = raw.get("donem") if raw.get("donem") in PERIODS else "gün"
    limit = raw.get("adet")
    return Plan(
        table=table,
        operation=operation,
        column=target,
        columns=tuple(dict.fromkeys(column(n) for n in listed)) if operation == "liste" else (),
        share=share,
        filters=filters("filtreler"),
        group=None if operation == "liste" else group,
        period=period,
        order=raw["sirala"] if raw.get("sirala") in ("azalan", "artan") else "yok",
        limit=limit if isinstance(limit, int) and 0 < limit < 100 else None,
        raw=raw,
    )


def _read_filter(raw: dict[str, Any], index: int, table: TableInfo) -> Filter:
    column, condition = table.columns[index], raw.get("kosul")
    if condition in ("boş", "dolu"):
        return Filter(index, str(condition))
    if condition not in (*COMPARISONS, "içerir"):
        raise PlanError(f"koşul yok: {condition!r}")
    value = raw.get("deger")
    values: list[Any] = value if isinstance(value, list) else [value]
    if not values or any(
        isinstance(v, bool) or not isinstance(v, str | int | float) for v in values
    ):
        raise PlanError(f"değer okunamadı: {value!r}")
    if column.kind == "sayı" and not all(isinstance(v, int | float) for v in values):
        raise PlanError(f"{column.name} sayı ister: {value!r}")
    if column.kind == "tarih" and not all(_DATE_VALUE.fullmatch(str(v)) for v in values):
        raise PlanError(f"{column.name} tarih ister: {value!r}")
    if column.kind == "metin" and condition not in ("eşit", "eşit_değil", "içerir"):
        raise PlanError(f"{column.name} metin sütunu: {condition}")
    if column.kind != "metin":
        if condition == "içerir":
            raise PlanError(f"{column.name} için 'içerir' olmaz")
        return Filter(index, str(condition), tuple(values))
    return Filter(index, str(condition), tuple(str(v) for v in values))
