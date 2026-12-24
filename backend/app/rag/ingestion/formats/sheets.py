"""Excel (.xlsx, .xlsm) ve CSV okuyucusu (F10.2, PLAN K-30).

Her çalışma sayfası satır gruplarına bölünür (varsayılan 40 satır); her grup önizlemenin bir
sayfasıdır ve başlık satırı her sayfada tekrar eder. Aramaya giden metin:
    Çalışma sayfası: Satışlar · satır 2–41
    Ay: Ocak · Bölge: Adana · Tutar: 1000
    ...
Başlığın her satırda tekrarlanması, tablonun ortasından alınan bir parçanın da anlaşılır
olmasını sağlar ("1000 neyin tutarı?").

Excel'den okunan değer, formülün KAYITLI sonucudur (data_only). Tarih "13.12.2026", yüzde
biçimli hücre "%15" olarak yazılır. Çok büyük sayfalar `table_max_rows`'ta kesilir, not düşülür.

F16.2: Uzun tablolar ayrıca `Converted.tables`'a (→ SQLite) konur. `table_preview_rows`'tan uzun
tabloda önizleme ilk satırlarla sınırlıdır; aramaya satırlar değil, sütun özeti sayfası girer.
CSV: kodlama (UTF-8 / Windows-1254) ve ayırıcı (, ; sekme |) kendiliğinden bulunur. Türkçe
Excel'in kaydettiği CSV'ler ";" ile ayrılır.
"""

import csv
import io
import zipfile
from collections.abc import Iterable
from dataclasses import replace
from datetime import date, datetime, time
from typing import Any

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from openpyxl.utils.exceptions import InvalidFileException

from app.core.errors import DocumentNoTextError, DocumentUnreadableError
from app.rag.ingestion.formats.base import Converted, ConvertOptions, ProgressCallback
from app.rag.ingestion.formats.render import (
    A4_LANDSCAPE,
    esc,
    paragraph_html,
    render_fixed,
    row_text,
)
from app.rag.ingestion.formats.text import decode_text
from app.rag.tables.data import Table, ValueRow, build_table, cell_value, describe

Row = tuple[int, list[str]]  # (dosyadaki satır numarası, hücreler)


def cell_text(value: Any, number_format: str = "General") -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "Evet" if value else "Hayır"
    if isinstance(value, datetime):
        if value.time() == time(0, 0):
            return value.strftime("%d.%m.%Y")
        return value.strftime("%d.%m.%Y %H:%M")
    if isinstance(value, date):
        return value.strftime("%d.%m.%Y")
    if isinstance(value, time):
        return value.strftime("%H:%M")
    if isinstance(value, (int, float)):
        if "%" in (number_format or ""):
            return f"%{value * 100:.4g}"
        if isinstance(value, float) and value.is_integer():
            return str(int(value))
        return f"{value:.10g}" if isinstance(value, float) else str(value)
    return " ".join(str(value).split())


def _trim(rows: Iterable[Row]) -> list[Row]:
    """Boş satırları ve sağdaki boş sütunları atar."""
    kept = [(n, cells) for n, cells in rows if any(c for c in cells)]
    if not kept:
        return []
    width = max(max((i + 1 for i, c in enumerate(cells) if c), default=0) for _, cells in kept)
    return [(n, (cells + [""] * width)[:width]) for n, cells in kept]


def _header(rows: list[Row]) -> tuple[list[str], list[Row]]:
    """İlk satır çoğunlukla metinse başlıktır; değilse sütun harfleri kullanılır."""
    first = rows[0][1]
    filled = [c for c in first if c]
    textual = [c for c in filled if not c.replace(".", "").replace(",", "").isdigit()]
    if filled and len(textual) >= max(1, len(filled) // 2):
        return first, rows[1:]
    return [f"Sütun {get_column_letter(i + 1)}" for i in range(len(first))], rows


def sheet_pages(
    sheet: str, rows: list[Row], per_page: int, label: str = "Çalışma sayfası"
) -> list[tuple[str, str]]:
    """Bir tablonun önizleme sayfaları: [(html, aramaya giden metin)]."""
    rows = _trim(rows)
    if not rows:
        return []
    header, body = _header(rows)
    names = [h or f"Sütun {get_column_letter(i + 1)}" for i, h in enumerate(header)]
    head_html = "<tr><th>#</th>" + "".join(f"<th>{esc(h)}</th>" for h in header) + "</tr>"
    if not body:  # yalnız başlık satırı olan sayfa
        body = [(rows[0][0], header)]
    pages: list[tuple[str, str]] = []
    for start in range(0, len(body), per_page):
        group = body[start : start + per_page]
        span = f"satır {group[0][0]}–{group[-1][0]}"
        title = f"{label}: {sheet} · {span}"
        cells = "".join(
            f"<tr><td>{n}</td>" + "".join(f"<td>{esc(c)}</td>" for c in row) + "</tr>"
            for n, row in group
        )
        html = paragraph_html(title, "h2") + f"<table>{head_html}{cells}</table>"
        lines = [title] + [row_text(names, row) for _, row in group]
        pages.append((html, "\n".join(line for line in lines if line)))
    return pages


def summary_page(table: Table) -> tuple[str, str]:
    """Büyük tablonun aranan sayfası: satır sayısı, sütunlar, değer aralıkları ve kategoriler."""
    info = table.info
    title = f"Tablo özeti: {info.name}"
    intro = f"{info.row_count} satır, {len(info.columns)} sütun."
    lines = [describe(c) for c in info.columns]
    html = paragraph_html(title, "h2") + paragraph_html(intro)
    html += "<ul>" + "".join(f"<li>{esc(line)}</li>" for line in lines) + "</ul>"
    return html, "\n".join([title, intro, *lines])


class _Pages:
    """Çalışma sayfalarını önizleme sayfalarına ve sorgulanabilir tablolara ayırır."""

    def __init__(self, options: ConvertOptions, notes: list[str]) -> None:
        self.options = options
        self.notes = notes
        self.sheets: list[tuple[str, str]] = []
        self.hidden: set[int] = set()  # vektöre çevrilmeyen önizleme sayfaları
        self.tables: list[Table] = []

    def add(
        self,
        name: str,
        rows: list[Row],
        values: list[ValueRow],
        *,
        label: str = "Çalışma sayfası",
        parse: bool = False,
    ) -> None:
        first = len(self.sheets) + 1
        per_page, preview = self.options.table_rows_per_page, self.options.table_preview_rows
        table = build_table(len(self.tables), name, first, values, parse=parse)
        if table is not None:
            self.tables.append(table)
        if table is None or table.info.row_count <= preview:
            self.sheets.extend(sheet_pages(name, rows, per_page, label))
            return
        self.sheets.append(summary_page(table))
        self.sheets.extend(sheet_pages(name, rows[: preview + 1], per_page, label))
        self.hidden.update(range(first + 1, len(self.sheets) + 1))
        self.notes.append(
            f"'{name}' tablosunda {table.info.row_count} satır var. Sorular bütün satırlar "
            f"üzerinden hesaplanır; önizlemede ilk {preview} satır gösterilir."
        )

    def finish(self, kind: str, name: str) -> Converted:
        if not self.sheets:
            raise DocumentNoTextError(detail=f"{name}: boş tablo")
        pdf, pages = render_fixed(self.sheets, A4_LANDSCAPE)
        pages = [replace(p, searchable=p.number not in self.hidden) for p in pages]
        return Converted(kind, pdf, pages, notes=self.notes, tables=self.tables)


def convert_xlsx(data: bytes, options: ConvertOptions, progress: ProgressCallback) -> Converted:
    try:
        workbook = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    except (InvalidFileException, zipfile.BadZipFile, KeyError, ValueError, OSError) as exc:
        raise DocumentUnreadableError(detail=f"xlsx: {type(exc).__name__}: {exc}") from exc
    notes: list[str] = []
    pages = _Pages(options, notes)
    try:
        names = workbook.sheetnames
        for index, name in enumerate(names):
            progress(0.8 * index / max(len(names), 1), f"Çalışma sayfası: {name}")
            worksheet = workbook[name]
            rows: list[Row] = []
            values: list[ValueRow] = []
            truncated = False
            for number, row in enumerate(worksheet.iter_rows(), start=1):
                if len(rows) >= options.table_max_rows:
                    truncated = True
                    break
                pairs = [(c.value, getattr(c, "number_format", "General")) for c in row]
                rows.append((number, [cell_text(v, f) for v, f in pairs]))
                values.append((number, [cell_value(v, f) for v, f in pairs]))
            if truncated:
                notes.append(
                    f"'{name}' sayfasının ilk {options.table_max_rows} satırı okundu, "
                    "gerisi alınmadı."
                )
            if getattr(worksheet, "sheet_state", "visible") != "visible":
                notes.append(f"'{name}' gizli bir çalışma sayfası; o da okundu.")
            pages.add(name, rows, values)
    finally:
        workbook.close()
    return pages.finish("xlsx", "xlsx")


def sniff_delimiter(sample: str) -> str:
    try:
        return csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
    except csv.Error:
        counts = {d: sample.count(d) for d in (";", ",", "\t", "|")}
        return max(counts, key=lambda d: counts[d]) if any(counts.values()) else ","


def convert_csv(data: bytes, options: ConvertOptions, progress: ProgressCallback) -> Converted:
    text = decode_text(data)
    delimiter = sniff_delimiter(text[:20000])
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    rows: list[Row] = []
    notes: list[str] = []
    for number, cells in enumerate(reader, start=1):
        if len(rows) >= options.table_max_rows:
            notes.append(f"İlk {options.table_max_rows} satır okundu, gerisi alınmadı.")
            break
        rows.append((number, [" ".join(c.split()) for c in cells]))
    progress(0.5, "Tablo hazırlanıyor")
    pages = _Pages(options, notes)
    values: list[ValueRow] = [(n, [cell_value(c) for c in cells]) for n, cells in rows]
    pages.add("CSV", rows, values, label="Tablo", parse=True)
    return pages.finish("csv", "csv")
