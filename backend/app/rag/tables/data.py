"""Tablo verisi (F16.2): satırlar, sütun türleri ve sütunların kısa özeti.

Hücreler SQLite'a olduğu gibi girer: sayı sayı, tarih "2026-10-26" ya da "2026-10-26 22:01:04"
(metin olarak sıralanınca zaman sırasıyla aynı), yüzde biçimli hücre 15 (0,15 değil; kullanıcı
"%15'ten büyük" diye sorar), boş hücre NULL.
"""

import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from datetime import date, datetime, time
from typing import Any, Literal

Scalar = str | int | float | None
Kind = Literal["sayı", "tarih", "metin"]
ValueRow = tuple[int, list[Scalar]]  # (dosyadaki satır numarası, değerler)

MIN_ROWS = 25  # bundan kısa tablo parça aramasıyla bütünüyle görülebilir
MAX_COLUMNS = 60
MAX_CATEGORIES = 30  # en çok bu kadar farklı değeri olan metin sütununun değerleri listelenir
HEADER_SEARCH = 10  # başlık satırı en geç bu sırada aranır (üstte tablo adı olabilir)

_DATE = re.compile(r"\d{4}-\d{2}-\d{2}(?: \d{2}:\d{2}:\d{2})?")
_TR_DATE = re.compile(r"(\d{1,2})[./](\d{1,2})[./](\d{4})(?: (\d{1,2}):(\d{2})(?::(\d{2}))?)?")
_PLAIN = re.compile(r"-?(?:0|[1-9]\d*)(?:\.\d+)?")
_THOUSANDS = re.compile(r"-?[1-9]\d{0,2}(?:\.\d{3})+")
_COMMA = re.compile(r"-?(?:0|[1-9]\d*|[1-9]\d{0,2}(?:\.\d{3})+),\d+")


@dataclass(frozen=True)
class Column:
    name: str
    kind: Kind
    categories: tuple[str, ...] = ()  # metin sütununun bütün değerleri (azsa)
    examples: tuple[str, ...] = ()
    low: Scalar = None  # sayı ve tarih sütununda en küçük / en büyük değer
    high: Scalar = None
    empty: int = 0

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "Column":
        lists = {k: tuple(raw[k]) for k in ("categories", "examples")}
        return cls(**{**raw, **lists})


@dataclass(frozen=True)
class TableInfo:
    """Tablonun satırları dışındaki her şeyi (istem ve sorgu bunu kullanır)."""

    index: int  # dokümandaki tablo sırası; SQLite'ta t<index>
    name: str
    page: int  # önizlemede tablonun başladığı sayfa
    row_count: int
    columns: tuple[Column, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "TableInfo":
        return cls(**{**raw, "columns": tuple(Column.from_dict(c) for c in raw["columns"])})


@dataclass(frozen=True)
class Table:
    info: TableInfo
    rows: list[ValueRow]


def cell_value(value: Any, number_format: str = "General") -> Scalar:
    if value is None:
        return None
    if isinstance(value, bool):
        return "Evet" if value else "Hayır"
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d" if value.time() == time(0, 0) else "%Y-%m-%d %H:%M:%S")
    if isinstance(value, date):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, time):
        return value.strftime("%H:%M")
    if isinstance(value, int | float):
        return round(value * 100, 10) if "%" in (number_format or "") else value
    text = " ".join(str(value).split())
    return None if not text or text.startswith("#") else text  # "#DIV/0!" gibi hata hücresi


def parse_texts(values: Sequence[Scalar]) -> list[Scalar]:
    """CSV sütunu: hepsi sayı ya da tarih yazımındaysa çevirir, yoksa metin bırakır.
    "007" gibi sıfırla başlayan kodlar sayı değildir."""
    texts = [v for v in values if v is not None]
    if not texts or not all(isinstance(v, str) for v in texts):
        return list(values)
    words = [str(v) for v in texts]
    styles: tuple[re.Pattern[str], ...]
    if any(_COMMA.fullmatch(w) for w in words) or all(_THOUSANDS.fullmatch(w) for w in words):
        styles = (_COMMA, _THOUSANDS, re.compile(r"-?(?:0|[1-9]\d*)"))  # 1.234,5
        turkish = True
    else:
        styles, turkish = (_PLAIN,), False
    if all(any(s.fullmatch(w) for s in styles) for w in words):

        def number(text: str) -> Scalar:
            plain = text.replace(".", "").replace(",", ".") if turkish else text
            return float(plain) if "." in plain else int(plain)

        return [None if v is None else number(str(v)) for v in values]
    if all(_TR_DATE.fullmatch(w) for w in words):
        return [None if v is None else _iso(str(v)) for v in values]
    return list(values)


def _iso(text: str) -> str:
    match = _TR_DATE.fullmatch(text)
    assert match is not None
    day, month, year, hour, minute, second = match.groups()
    iso = f"{year}-{int(month):02}-{int(day):02}"
    return iso if hour is None else f"{iso} {int(hour):02}:{minute}:{second or '00'}"


def _header_index(rows: Sequence[ValueRow]) -> int | None:
    """Başlık satırı: sütunların çoğunu dolduran ilk satır; bütün hücreleri metin olmalı."""
    width = max(len(cells) for _, cells in rows)
    for i, (_, cells) in enumerate(rows[:HEADER_SEARCH]):
        filled = [c for c in cells if c is not None]
        if len(filled) >= max(2, 0.7 * width):
            texts = all(isinstance(c, str) and not _DATE.fullmatch(c) for c in filled)
            return i if texts else None
    return None


def _names(cells: Sequence[Scalar]) -> list[str]:
    names: list[str] = []
    for i, cell in enumerate(cells, start=1):
        base = str(cell) if cell is not None else f"Sütun {i}"
        name, n = base, 2
        while name in names:
            name, n = f"{base} ({n})", n + 1
        names.append(name)
    return names


def _column(name: str, values: Sequence[Scalar]) -> Column:
    filled = [v for v in values if v is not None]
    empty = len(values) - len(filled)
    numbers = [v for v in filled if isinstance(v, int | float)]
    if filled and len(numbers) >= 0.9 * len(filled):
        return Column(name, "sayı", low=min(numbers), high=max(numbers), empty=empty)
    texts = [str(v) for v in filled]
    dates = [t for t in texts if _DATE.fullmatch(t)]
    if filled and len(dates) >= 0.9 * len(filled):
        return Column(name, "tarih", low=min(dates), high=max(dates), empty=empty)
    counts = Counter(texts)
    if len(counts) <= MAX_CATEGORIES and all(len(t) <= 80 for t in counts):
        return Column(name, "metin", categories=tuple(sorted(counts)), empty=empty)
    examples = tuple(t[:40] for t in list(counts)[:2])
    return Column(name, "metin", examples=examples, empty=empty)


def _is_data(column: Column, rows: int) -> bool:
    """Ölçüm/kayıt sütunu mu? Yarısı dolu bir sayı ya da tarih, ya da yinelenen kategori."""
    filled = rows - column.empty
    if column.kind != "metin":
        return filled >= rows / 2
    return 0 < len(column.categories) <= filled / 3


def build_table(
    index: int, name: str, page: int, rows: Sequence[ValueRow], *, parse: bool = False
) -> Table | None:
    """Satırlardan sorgulanabilir tablo. Başlığı bulunamayan ya da kısa sayfa için None."""
    rows = [r for r in rows if any(c is not None for c in r[1])]
    if len(rows) <= MIN_ROWS:
        return None
    head = _header_index(rows)
    if head is None:
        return None
    body = rows[head + 1 :]
    width = max(len(cells) for _, cells in rows[head:])
    if len(body) < MIN_ROWS or width > MAX_COLUMNS:
        return None

    def padded(cells: Sequence[Scalar]) -> list[Scalar]:
        return [*cells, *[None] * (width - len(cells))]

    names = _names(padded(rows[head][1]))
    columns = [list(c) for c in zip(*(padded(cells) for _, cells in body), strict=True)]
    if parse:
        columns = [parse_texts(c) for c in columns]
    # Başlığı da değeri de olmayan sütunlar atılır.
    keep = [
        i
        for i, c in enumerate(columns)
        if any(v is not None for v in c) or (i < len(rows[head][1]) and rows[head][1][i])
    ]
    info = TableInfo(
        index, name, page, len(body), tuple(_column(names[i], columns[i]) for i in keep)
    )
    if not any(_is_data(c, info.row_count) for c in info.columns):
        return None  # sütun sözlüğü, açıklama listesi: düz metindir, aramayla cevaplanır
    values = zip(*(columns[i] for i in keep), strict=True)
    return Table(info, [(n, list(v)) for (n, _), v in zip(body, values, strict=True)])


def describe(column: Column) -> str:
    """Sütunun tek satırlık tanımı (istemde ve aranan özet sayfasında)."""
    if column.categories:
        detail = "değerler: " + ", ".join(column.categories)
    elif column.kind == "metin":
        detail = "örnek: " + ", ".join(column.examples)
    else:
        detail = f"{column.low} ile {column.high} arası"
    blank = f"; {column.empty} satırda boş" if column.empty else ""
    return f"{column.name} ({column.kind}; {detail}{blank})"
