"""Planı çalıştırmak (F16.3): SQL'i kod kurar, SQLite hesaplar, cevap Türkçe yazılır.

Sütun adları SQL'e hiç girmez (c0, c1 …), değerler parametredir. Boş hücre hiçbir grubun ya da
ortalamanın içine girmez. Cevabın sonunda hangi koşulla hesaplandığı yazar; model soruyu yanlış
anladıysa kullanıcı bunu oradan görür.
"""

import sqlite3
from dataclasses import dataclass
from typing import Any

from app.rag.generation.postprocess import normalize
from app.rag.tables.data import Scalar
from app.rag.tables.plan import Filter, Plan

MAX_GROUPS = 50
MAX_ROWS = 20
MAX_TIES = 5
_SIGNS = {
    "eşit": "=",
    "eşit_değil": "<>",
    "büyük": ">",
    "büyük_eşit": ">=",
    "küçük": "<",
    "küçük_eşit": "<=",
}
_SHOWN_SIGNS = {**_SIGNS, "eşit_değil": "≠", "büyük_eşit": "≥", "küçük_eşit": "≤"}
_AGGREGATES = {"ortalama": "avg", "toplam": "sum", "en_yuksek": "max", "en_dusuk": "min"}
_LABELS = {
    "say": "Satır sayısı",
    "oran": "Oran (%)",
    "ortalama": "Ortalama",
    "toplam": "Toplam",
    "en_yuksek": "En yüksek",
    "en_dusuk": "En düşük",
    "farkli": "Farklı değer",
}
_PERIODS = {"yıl": (1, 4), "ay": (1, 7), "gün": (1, 10), "saat": (12, 2)}


@dataclass(frozen=True)
class TableAnswer:
    text: str
    matched: int  # filtreye uyan satır sayısı


# ---------------------------------------------------------------- yazım
def show(value: Scalar, decimals: int = 3) -> str:
    """Türkçe yazım: 41570 → 41.570 · 550.0967 → 550,097 · 2026-10-26 → 26.10.2026"""
    if value is None:
        return "–"
    if isinstance(value, int | float):
        text = f"{value:,.{decimals}f}" if isinstance(value, float) else f"{value:,}"
        if "." in text:
            text = text.rstrip("0").rstrip(".")
        return text.replace(",", " ").replace(".", ",").replace(" ", ".")
    head, _, clock = value.partition(" ")
    parts = head.split("-")
    if parts[0].isdigit() and len(parts[0]) == 4 and all(len(p) == 2 for p in parts[1:]):
        shown = ".".join(reversed(parts))
        return f"{shown} {clock}" if clock else shown
    return value


def _cell(text: str) -> str:
    return text.replace("|", "\\|")


def _md_table(header: list[str], rows: list[list[str]]) -> str:
    lines = [header, ["---"] * len(header), *rows]
    return "\n".join("| " + " | ".join(_cell(c) for c in line) + " |" for line in lines)


def _shown_filter(plan: Plan, item: Filter) -> str:
    column = plan.table.columns[item.column]
    if item.condition in ("boş", "dolu"):
        return f"{column.name} {item.condition}"
    values = " ya da ".join(
        str(v) if column.kind == "metin" else show(v, decimals=6) for v in item.values
    )
    sign = "içinde geçen:" if item.condition == "içerir" else _SHOWN_SIGNS[item.condition]
    return f"{column.name} {sign} {values}"


# ---------------------------------------------------------------- SQL
def _where(plan: Plan, filters: tuple[Filter, ...]) -> tuple[str, list[Scalar]]:
    parts: list[str] = []
    params: list[Scalar] = []
    for item in filters:
        name, kind = f"c{item.column}", plan.table.columns[item.column].kind
        if item.condition in ("boş", "dolu"):
            parts.append(f"{name} IS {'NOT ' if item.condition == 'dolu' else ''}NULL")
            continue
        negative = item.condition == "eşit_değil"
        options: list[str] = []
        for value in item.values:
            if kind == "metin":
                like = item.condition == "içerir"
                options.append(f"instr(norm({name}), ?) > 0" if like else f"norm({name}) = ?")
                params.append(normalize(str(value)))
            elif kind == "tarih":  # "2026-10" bütün ayı, "2026-10-26" bütün günü anlatır
                sign = "=" if negative else _SIGNS[item.condition]
                options.append(f"substr({name}, 1, {len(str(value))}) {sign} ?")
                params.append(str(value))
            else:
                sign = "=" if negative else _SIGNS[item.condition]
                options.append(f"(typeof({name}) <> 'text' AND {name} {sign} ?)")
                params.append(value)
        clause = "(" + " OR ".join(options) + ")"
        parts.append(f"({name} IS NULL OR NOT {clause})" if negative else clause)
    return " AND ".join(parts) or "1", params


def _measure(plan: Plan) -> tuple[str, list[Scalar], str]:
    """(SQL ifadesi, parametreleri, ek koşul)"""
    if plan.operation == "say":
        return "count(*)", [], "1"
    if plan.operation == "oran":
        clause, params = _where(plan, plan.share)
        return f"100.0 * sum(CASE WHEN {clause} THEN 1 ELSE 0 END) / count(*)", params, "1"
    name = f"c{plan.column}"
    if plan.operation == "farkli":
        return f"count(DISTINCT {name})", [], "1"
    return f"{_AGGREGATES[plan.operation]}({name})", [], f"typeof({name}) IN ('integer', 'real')"


def run_plan(connection: sqlite3.Connection, plan: Plan) -> TableAnswer:
    connection.create_function("norm", 1, _norm, deterministic=True)
    source = f"t{plan.table.index}"
    where, params = _where(plan, plan.filters)
    matched = int(
        connection.execute(f"SELECT count(*) FROM {source} WHERE {where}", params).fetchone()[0]
    )
    if matched == 0:
        body = "Bu koşullara uyan satır yok."
    elif plan.operation == "liste":
        body = _list(connection, plan, source, where, params, matched)
    elif plan.group is not None:
        body = _grouped(connection, plan, source, where, params)
    else:
        body = _single(connection, plan, source, where, params, matched)
    return TableAnswer(f"{body}\n\n{_basis(plan, matched)}", matched)


def _norm(value: Any) -> str | None:
    return None if value is None else normalize(str(value))


def _list(
    connection: sqlite3.Connection,
    plan: Plan,
    source: str,
    where: str,
    params: list[Scalar],
    matched: int,
) -> str:
    columns = tuple(dict.fromkeys((0, *plan.columns)))
    names = ", ".join(f"c{c}" for c in columns)
    limit = min(plan.limit or MAX_ROWS, MAX_ROWS)
    order = "satir"
    if plan.order != "yok" and plan.columns:
        order = f"c{plan.columns[0]} {'DESC' if plan.order == 'azalan' else 'ASC'}, satir"
    rows = connection.execute(
        f"SELECT satir, {names} FROM {source} WHERE {where} ORDER BY {order} LIMIT {limit}", params
    ).fetchall()
    header = ["Satır", *(plan.table.columns[c].name for c in columns)]
    table = _md_table(header, [[str(r[0]), *(show(v) for v in r[1:])] for r in rows])
    if matched == len(rows):
        return f"**{show(matched)}** satır bulundu.\n\n{table}"
    return f"**{show(matched)}** satır bulundu, {len(rows)} tanesi:\n\n{table}"


def _grouped(
    connection: sqlite3.Connection, plan: Plan, source: str, where: str, params: list[Scalar]
) -> str:
    assert plan.group is not None
    key = f"c{plan.group}"
    if plan.period is not None:
        start, length = _PERIODS[plan.period]
        key = f"nullif(substr({key}, {start}, {length}), '')"
    measure, measure_params, guard = _measure(plan)
    order = {"azalan": "2 DESC, 1", "artan": "2, 1"}.get(plan.order, "1")
    rows = connection.execute(
        f"SELECT {key}, {measure}, count(*) FROM {source} "
        f"WHERE {where} AND {guard} AND {key} IS NOT NULL GROUP BY 1 ORDER BY {order}",
        [*measure_params, *params],
    ).fetchall()
    name = plan.table.columns[plan.group].name
    if not rows:
        return f"{name} sütunu bu satırlarda boş."
    twins = _twins(connection, plan, source)
    rows = [(f"{r[0]} ({twins[r[0]]})" if r[0] in twins else r[0], *r[1:]) for r in rows]
    limit = min(plan.limit or MAX_GROUPS, MAX_GROUPS)
    shown = rows[:limit]
    if plan.order != "yok":  # sınırda eşitlik varsa eşit olanlar da gösterilir
        shown += [r for r in rows[limit : limit + MAX_TIES] if r[1] == shown[-1][1]]
    header = [name, _label(plan)]
    counts = plan.operation != "say"
    if counts:
        header.append("Satır sayısı")
    table = _md_table(
        header, [[show(r[0]), show(r[1]), *([show(r[2])] if counts else [])] for r in shown]
    )
    more = (
        f"\n\n{len(rows)} grubun {len(shown)} tanesi gösterildi." if len(rows) > len(shown) else ""
    )
    if plan.order == "yok" or not plan.limit:
        return table + more
    if len(shown) > 1:
        return table + more
    return f"**{show(rows[0][0])}** ({_label(plan)}: **{show(rows[0][1])}**)"


def _twins(connection: sqlite3.Connection, plan: Plan, source: str) -> dict[str, str]:
    """Gruplanan sütunla birebir eşleşen sütunun değerleri (kod → ad): "EL-MC (mikro çatlak)"."""
    assert plan.group is not None
    columns = plan.table.columns
    count = len(columns[plan.group].categories)
    for i, other in enumerate(columns):
        if i == plan.group or count < 2 or len(other.categories) != count:
            continue
        pairs = connection.execute(
            f"SELECT DISTINCT c{plan.group}, c{i} FROM {source} "
            f"WHERE c{plan.group} IS NOT NULL OR c{i} IS NOT NULL LIMIT {count + 1}"
        ).fetchall()
        if len(pairs) == count and all(a is not None and b is not None for a, b in pairs):
            return {str(a): str(b) for a, b in pairs}
    return {}


def _single(
    connection: sqlite3.Connection,
    plan: Plan,
    source: str,
    where: str,
    params: list[Scalar],
    matched: int,
) -> str:
    if plan.operation == "say":
        return f"**{show(matched)}** satır."
    measure, measure_params, guard = _measure(plan)
    value = connection.execute(
        f"SELECT {measure} FROM {source} WHERE {where} AND {guard}", [*measure_params, *params]
    ).fetchone()[0]
    if value is None:
        return f"{plan.table.columns[plan.column or 0].name} sütunu bu satırlarda boş."
    if plan.operation == "oran":
        clause, share = _where(plan, plan.share)
        count = connection.execute(
            f"SELECT count(*) FROM {source} WHERE {where} AND {clause}", [*params, *share]
        ).fetchone()[0]
        return f"**%{show(value)}** ({show(matched)} satırın {show(count)} tanesi)"
    text = f"{_label(plan)}: **{show(value)}**"
    if plan.operation not in ("en_yuksek", "en_dusuk"):
        return text
    limit = min(plan.limit or 1, MAX_ROWS)
    direction = "DESC" if plan.operation == "en_yuksek" else "ASC"
    name = f"c{plan.column}"
    rows = connection.execute(
        f"SELECT satir, c0, {name} FROM {source} WHERE {where} AND {guard} "
        f"ORDER BY {name} {direction}, satir LIMIT {limit + MAX_TIES}",
        params,
    ).fetchall()
    shown = [r for i, r in enumerate(rows) if i < limit or r[2] == rows[limit - 1][2]]
    columns = plan.table.columns
    header = ["Satır", columns[0].name, columns[plan.column or 0].name]
    return text + "\n\n" + _md_table(header, [[str(r[0]), show(r[1]), show(r[2])] for r in shown])


def _label(plan: Plan) -> str:
    label = _LABELS[plan.operation]
    if plan.column is None:
        return label
    return f"{label} {plan.table.columns[plan.column].name}"


def _basis(plan: Plan, matched: int) -> str:
    """Hesabın dayanağı: tablo, koşullar, kapsanan satırlar."""
    total = plan.table.row_count
    parts = [f"“{plan.table.name}” tablosunun {show(total)} satırının tamamı tarandı"]
    if plan.filters:
        conditions = " ve ".join(_shown_filter(plan, f) for f in plan.filters)
        parts.append(f"koşul: {conditions} ({show(matched)} satır)")
    if plan.share:
        parts.append("oranı alınan: " + " ve ".join(_shown_filter(plan, f) for f in plan.share))
    if plan.group is not None:
        period = f" ({plan.period})" if plan.period else ""
        parts.append(f"gruplama: {plan.table.columns[plan.group].name}{period}")
        blank = plan.table.columns[plan.group].empty
        if blank:
            parts.append("bu sütunu boş olan satırlar gruplara girmedi")
    return f"*Hesap: {'; '.join(parts)}.* [1]"
