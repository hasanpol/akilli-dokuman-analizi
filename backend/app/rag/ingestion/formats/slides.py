"""PowerPoint (.pptx) okuyucusu (F10.2, PLAN K-30): her slayt önizlemenin bir sayfasıdır.

Bir slayttan okunanlar, ekrandaki okuma sırasıyla (yukarıdan aşağıya, soldan sağa):
  - başlık ve metin kutuları (madde düzeyleriyle), gruplanmış şekillerin içi dahil
  - tablolar (aramaya her satır başlıklarıyla)
  - grafikler: başlık, kategoriler ve seri değerleri ("Bütçe 2026: Ocak 120, Şubat 140")
  - resimlerdeki yazı (OCR, office_images)
  - konuşmacı notları (sunumun asıl anlatımı çoğu zaman buradadır)
Kaynak "sayfa 3" dediğinde bu 3. slayttır; arayüz birimi "slayt" diye gösterir.
"""

import io
import zipfile
from collections.abc import Iterator
from typing import Any

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.exc import PackageNotFoundError

from app.core.errors import DocumentUnreadableError
from app.rag.ingestion.formats.base import Converted, ConvertOptions, ProgressCallback
from app.rag.ingestion.formats.office_images import ImageReader
from app.rag.ingestion.formats.render import SLIDE, esc, paragraph_html, render_fixed, row_text

SLIDE_CSS = """
h1 { font-size: 22pt; color: #0f5132; margin-bottom: 10pt; }
p { font-size: 13pt; }
td, th { font-size: 11pt; }
.note { font-size: 10pt; }
"""


def _ordered(shapes: Any) -> Iterator[Any]:
    """Şekilleri okuma sırasıyla verir; grupların içine iner."""

    def key(shape: Any) -> tuple[int, int]:
        return (shape.top or 0, shape.left or 0)

    for shape in sorted(shapes, key=key):
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from _ordered(shape.shapes)
        else:
            yield shape


def _number(value: Any) -> str:
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return "" if value is None else str(value)


def _chart(shape: Any) -> tuple[str, str]:
    chart = shape.chart
    title = ""
    if chart.has_title and chart.chart_title.has_text_frame:
        title = chart.chart_title.text_frame.text.strip()
    lines = [f"Grafik: {title}" if title else "Grafik"]
    try:
        plot = chart.plots[0]
        categories = [str(c) for c in plot.categories]
        for series in plot.series:
            values = [_number(v) for v in series.values]
            pairs = ", ".join(f"{c} {v}" for c, v in zip(categories, values, strict=False))
            lines.append(f"{series.name}: {pairs}" if series.name else pairs)
    except (IndexError, KeyError, AttributeError, ValueError):
        pass  # bazı grafik türlerinin verisi okunamıyor; başlık yine de kalır
    text = "\n".join(lines)
    return paragraph_html(text, "p", "ocr"), text


def _table(shape: Any) -> tuple[str, str]:
    rows = [[" ".join(cell.text.split()) for cell in row.cells] for row in shape.table.rows]
    rows = [r for r in rows if any(r)]
    if not rows:
        return "", ""
    header, body = rows[0], rows[1:]
    html = "<table><tr>" + "".join(f"<th>{esc(c)}</th>" for c in header) + "</tr>"
    html += "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in r) + "</tr>" for r in body)
    html += "</table>"
    names = [h or f"Sütun {i + 1}" for i, h in enumerate(header)]
    text = "\n".join([row_text(names, r) for r in body] or [" · ".join(header)])
    return html, text


def _text_frame(shape: Any, is_title: bool) -> tuple[str, str]:
    html: list[str] = []
    text: list[str] = []
    for paragraph in shape.text_frame.paragraphs:
        line = "".join(run.text for run in paragraph.runs).strip() or paragraph.text.strip()
        if not line:
            continue
        if is_title:
            html.append(f"<h1>{esc(line)}</h1>")
            text.append(line)
        elif paragraph.level:
            html.append(f'<p style="margin-left:{18 * paragraph.level}pt">• {esc(line)}</p>')
            text.append(f"• {line}")
        else:
            html.append(paragraph_html(line))
            text.append(line)
    return "".join(html), "\n".join(text)


def _slide(slide: Any, number: int, images: ImageReader) -> tuple[str, str]:
    html: list[str] = []
    text: list[str] = []
    title_shape = slide.shapes.title
    if slide.element.get("show") == "0":
        html.append(paragraph_html(f"(Gizli slayt {number})", "p", "muted"))
    for shape in _ordered(slide.shapes):
        part_html, part_text = "", ""
        if getattr(shape, "has_table", False) and shape.has_table:
            part_html, part_text = _table(shape)
        elif getattr(shape, "has_chart", False) and shape.has_chart:
            part_html, part_text = _chart(shape)
        elif shape.shape_type == MSO_SHAPE_TYPE.PICTURE or hasattr(shape, "image"):
            try:
                ocr = images.text_of(shape.image.blob)
            except (AttributeError, ValueError, KeyError):
                ocr = ""
            if ocr:
                part_html = paragraph_html("[Resimdeki yazı]\n" + ocr, "p", "ocr")
                part_text = ocr
        elif shape.has_text_frame:
            is_title = title_shape is not None and shape.shape_id == title_shape.shape_id
            part_html, part_text = _text_frame(shape, is_title)
        if part_text.strip():
            html.append(part_html)
            text.append(part_text)
    if slide.has_notes_slide:
        notes = slide.notes_slide.notes_text_frame
        note = notes.text.strip() if notes is not None else ""
        if note:
            html.append(paragraph_html("Konuşmacı notu:\n" + note, "div", "note"))
            text.append("Konuşmacı notu: " + note)
    if not text:
        html.append(paragraph_html(f"Slayt {number}: metin yok", "p", "muted"))
    return "".join(html), "\n".join(text)


def convert_pptx(data: bytes, options: ConvertOptions, progress: ProgressCallback) -> Converted:
    try:
        presentation = Presentation(io.BytesIO(data))
    except (PackageNotFoundError, zipfile.BadZipFile, KeyError, ValueError) as exc:
        raise DocumentUnreadableError(detail=f"pptx: {type(exc).__name__}: {exc}") from exc
    images = ImageReader(options)
    slides = list(presentation.slides)
    sheets: list[tuple[str, str]] = []
    for number, slide in enumerate(slides, start=1):
        progress(0.85 * number / max(len(slides), 1), f"Slayt {number} / {len(slides)}")
        sheets.append(_slide(slide, number, images))
    pdf, pages = render_fixed(sheets, SLIDE, SLIDE_CSS)
    return Converted("pptx", pdf, pages, notes=images.notes())
