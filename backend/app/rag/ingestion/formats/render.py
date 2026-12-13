"""HTML → önizleme PDF'i dizgisi (F10.2, PLAN K-30).

Word, metin ve tablo dosyalarının önizlemesi burada üretilir. Okuyucu içeriği "blok"lara
böler. Her blok iki şey taşır:
  html : önizlemede nasıl görüneceği (başlık, paragraf, tablo satırı…)
  text : aramaya hangi metnin gideceği. Tablolarda bu, satırın başlıklarıyla birlikte yazılmış
         hâlidir ("Ay: Ocak · Tutar: 1000"): 500 karakterlik bir parça tablonun başlık satırından
         kopsa bile hangi sayının neyi anlattığı bellidir.
PyMuPDF'in Story aracı HTML'i A4 sayfalara dizer ve her bloğun (kimliği olan HTML öğesinin)
hangi sayfaya düştüğünü bildirir. Sayfa metni = o sayfaya düşen blokların `text`'i. Böylece
atıf ("sayfa 3") önizlemede gerçekten görünen sayfayı gösterir.

İki yol var:
  render_flow  : içerik akar, sayfaları dizgi motoru belirler (Word, metin, HTML).
  render_fixed : her "sayfa" kendi içeriğiyle tek sayfaya sığdırılır (slayt, tablo sayfası);
                 sığmazsa yazı küçültülür. Slayt 3 her zaman önizlemenin 3. sayfasıdır.
"""

import html as html_lib
import io
from collections.abc import Sequence
from dataclasses import dataclass

import pymupdf

from app.rag.types import Page

A4 = pymupdf.paper_rect("a4")
A4_LANDSCAPE = pymupdf.Rect(0, 0, A4.height, A4.width)
SLIDE = pymupdf.Rect(0, 0, 960, 540)  # 16:9
MARGIN = 48

BASE_CSS = """
body { font-family: sans-serif; font-size: 10.5pt; line-height: 1.4; color: #1d2320; }
h1 { font-size: 17pt; margin: 0 0 8pt 0; }
h2 { font-size: 14pt; margin: 10pt 0 6pt 0; }
h3 { font-size: 12pt; margin: 8pt 0 4pt 0; }
h4, h5, h6 { font-size: 11pt; margin: 6pt 0 3pt 0; }
p { margin: 0 0 5pt 0; }
.pre { white-space: pre-wrap; font-family: monospace; font-size: 9.5pt; }
.li { margin-left: 14pt; }
.muted { color: #5b6661; font-size: 9pt; }
.note { border-top: 1px solid #b8c4be; margin-top: 10pt; padding-top: 4pt; color: #39443f; }
.ocr { border: 1px dashed #9aa8a1; padding: 4pt; color: #39443f; font-size: 9.5pt; }
table { border-collapse: collapse; margin: 4pt 0 8pt 0; }
td, th { border: 1px solid #8f9b95; padding: 2pt 4pt; vertical-align: top; font-size: 9pt; }
th { background-color: #e6ece9; font-weight: bold; }
"""


def esc(text: str) -> str:
    return html_lib.escape(text, quote=False)


def paragraph_html(text: str, tag: str = "p", css_class: str = "") -> str:
    """Düz metni güvenli HTML'e çevirir; satır sonları korunur."""
    cls = f' class="{css_class}"' if css_class else ""
    return f"<{tag}{cls}>{esc(text).replace(chr(10), '<br/>')}</{tag}>"


@dataclass
class Block:
    """Bir içerik bloğu: paragraf, başlık ya da tablo."""

    html: str = ""
    text: str = ""
    page_break_before: bool = False
    # Tablo: satır satır yerleşir, her satırın sayfası ayrı bulunur.
    rows_html: Sequence[str] = ()
    rows_text: Sequence[str] = ()
    table_head_html: str = ""


def table_block(header: list[str], rows: list[list[str]], caption: str = "") -> Block:
    """Başlıklı tablo bloğu. Aramaya giden metin her satırda başlıkları tekrarlar."""
    names = [h.strip() or f"Sütun {i + 1}" for i, h in enumerate(header)]
    head_html = "<tr>" + "".join(f"<th>{esc(h)}</th>" for h in header) + "</tr>"
    rows_html = ["<tr>" + "".join(f"<td>{esc(c)}</td>" for c in row) + "</tr>" for row in rows]
    rows_text = [row_text(names, row) for row in rows]
    if not rows:  # tek satırlık tablo: başlık satırının kendisi içeriktir
        rows_text = [" · ".join(c for c in header if c.strip())]
    return Block(
        html=paragraph_html(caption, "p", "muted") if caption else "",
        text=caption,
        rows_html=rows_html,
        rows_text=rows_text,
        table_head_html=head_html,
    )


def row_text(names: Sequence[str], row: Sequence[str]) -> str:
    """["Ay", "Tutar"], ["Ocak", "1000"] → "Ay: Ocak · Tutar: 1000" (boş hücreler atlanır)."""
    parts = [f"{name}: {value}" for name, value in zip(names, row, strict=False) if value.strip()]
    return " · ".join(parts)


def _flow_html(blocks: Sequence[Block]) -> str:
    out: list[str] = []
    for b, block in enumerate(blocks):
        style = ' style="page-break-before: always"' if block.page_break_before and b else ""
        out.append(f'<div id="b{b}"{style}>{block.html}</div>')
        if block.rows_html or block.table_head_html:
            rows = "".join(
                row.replace("<tr>", f'<tr id="b{b}r{r}">', 1)
                for r, row in enumerate(block.rows_html)
            )
            out.append(f"<table>{block.table_head_html}{rows}</table>")
    return "".join(out)


def render_flow(blocks: Sequence[Block], css: str = "") -> tuple[bytes, list[Page]]:
    """Blokları A4 sayfalara akıtır. Dönen: (PDF baytları, sayfa metinleri)."""
    if not blocks:
        blocks = [Block(html="<p> </p>")]
    story = pymupdf.Story(_flow_html(blocks), user_css=BASE_CSS + css)
    positions: dict[str, int] = {}

    def remember(position: object) -> None:
        element_id = getattr(position, "id", "")
        if element_id and element_id not in positions:
            positions[element_id] = int(getattr(position, "page_num", 0))

    buffer = io.BytesIO()
    writer = pymupdf.DocumentWriter(buffer)
    where = A4 + (MARGIN, MARGIN, -MARGIN, -MARGIN)
    page_number = 0
    more = True
    while more:
        device = writer.begin_page(A4)
        more, _ = story.place(where)
        story.element_positions(remember, {"page_num": page_number})
        story.draw(device)
        writer.end_page()
        page_number += 1
    writer.close()

    texts: list[list[str]] = [[] for _ in range(page_number)]
    last = 0
    for b, block in enumerate(blocks):
        last = positions.get(f"b{b}", last)
        if block.text.strip():
            texts[last].append(block.text)
        for r, text in enumerate(block.rows_text):
            last = positions.get(f"b{b}r{r}", last)
            if text.strip():
                texts[last].append(text)
    pages = [Page(number=i + 1, text="\n".join(t)) for i, t in enumerate(texts)]
    return buffer.getvalue(), pages


def render_fixed(
    sheets: Sequence[tuple[str, str]],
    page_rect: pymupdf.Rect = A4_LANDSCAPE,
    css: str = "",
) -> tuple[bytes, list[Page]]:
    """Her (html, metin) çifti TEK bir sayfa olur; sığmayan içerik küçültülür."""
    doc = pymupdf.open()
    pages: list[Page] = []
    for number, (content_html, text) in enumerate(sheets, start=1):
        page = doc.new_page(width=page_rect.width, height=page_rect.height)
        margin = 28 if page_rect.width > page_rect.height else MARGIN
        box = page.rect + (margin, margin, -margin, -margin)
        page.insert_htmlbox(box, content_html or "<p> </p>", css=BASE_CSS + css, scale_low=0)
        pages.append(Page(number=number, text=text))
    data = doc.tobytes(garbage=3, deflate=True)
    doc.close()
    return data, pages
