"""Metin (.txt), Markdown (.md) ve HTML okuyucuları (F10.2).

Kodlama tespiti (`decode_text`): BOM varsa ona göre (UTF-8, UTF-16); yoksa UTF-8 denenir,
olmazsa Windows-1254 (Türkçe Windows'un Not Defteri ve eski programlarının kodlaması).
BOM'suz UTF-16 da çift baytların sıfır deseninden tanınır. İçinde çok sayıda kontrol
karakteri olan "metin" aslında ikili dosyadır ve reddedilir.

Markdown hafifçe çözümlenir: başlık (#), madde (- * 1.), kod bloğu (```) ve tablo (| a | b |).
HTML'den betik ve stil atılır, sayfa PyMuPDF'in HTML dizgisiyle önizlemeye çevrilir.
"""

import io
import re

import pymupdf

from app.core.errors import DocumentNoTextError, DocumentUnreadableError
from app.rag.ingestion.formats.base import Converted, ConvertOptions, ProgressCallback
from app.rag.ingestion.formats.render import (
    A4,
    BASE_CSS,
    MARGIN,
    Block,
    esc,
    paragraph_html,
    render_flow,
    table_block,
)
from app.rag.types import Page


def decode_text(data: bytes) -> str:
    if data.startswith(b"\xef\xbb\xbf"):
        text = data[3:].decode("utf-8", errors="replace")
    elif data.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = data.decode("utf-16", errors="replace")
    elif len(data) >= 4 and data[1:200:2].count(0) > 0.4 * len(data[1:200:2]):
        text = data.decode("utf-16-le", errors="replace")
    elif len(data) >= 4 and data[0:200:2].count(0) > 0.4 * len(data[0:200:2]):
        text = data.decode("utf-16-be", errors="replace")
    else:
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            text = data.decode("cp1254", errors="replace")
    sample = text[:5000]
    control = sum(1 for ch in sample if ord(ch) < 32 and ch not in "\n\r\t\f")
    if sample and control > 0.05 * len(sample):
        raise DocumentUnreadableError(detail="metin dosyası değil (ikili içerik)")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _paragraphs(text: str) -> list[str]:
    return [p.strip("\n") for p in re.split(r"\n[ \t]*\n", text) if p.strip()]


def convert_text(data: bytes, options: ConvertOptions, progress: ProgressCallback) -> Converted:
    text = decode_text(data)
    blocks = [Block(html=paragraph_html(p, "p", "pre"), text=p) for p in _paragraphs(text)]
    if not blocks:
        raise DocumentNoTextError(detail="boş metin dosyası")
    progress(0.5, "Önizleme hazırlanıyor")
    pdf, pages = render_flow(blocks)
    return Converted("text", pdf, pages)


_MD_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
_MD_ITEM = re.compile(r"^(\s*)(?:[-*+]|\d+[.)])\s+(.*)$")
_MD_TABLE_SEP = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$")
_MD_INLINE = re.compile(r"(\*\*|__|`|\*(?=\S)|(?<=\S)\*)")


def _plain(text: str) -> str:
    """Satır içi Markdown işaretlerini atar; [metin](adres) → metin."""
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return _MD_INLINE.sub("", text)


def _cells(line: str) -> list[str]:
    return [_plain(c.strip()) for c in line.strip().strip("|").split("|")]


def markdown_blocks(text: str) -> list[Block]:
    blocks: list[Block] = []
    lines = text.split("\n")
    i = 0
    paragraph: list[str] = []

    def flush() -> None:
        if paragraph:
            joined = _plain(" ".join(s.strip() for s in paragraph))
            blocks.append(Block(html=paragraph_html(joined), text=joined))
            paragraph.clear()

    while i < len(lines):
        line = lines[i]
        if line.strip().startswith("```"):
            flush()
            code: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            body = "\n".join(code)
            if body.strip():
                blocks.append(Block(html=paragraph_html(body, "p", "pre"), text=body))
        elif (heading := _MD_HEADING.match(line)) is not None:
            flush()
            level, title = len(heading.group(1)), _plain(heading.group(2))
            blocks.append(Block(html=f"<h{level}>{esc(title)}</h{level}>", text=title))
        elif "|" in line and i + 1 < len(lines) and _MD_TABLE_SEP.match(lines[i + 1]):
            flush()
            header = _cells(line)
            rows: list[list[str]] = []
            i += 2
            while i < len(lines) and "|" in lines[i] and lines[i].strip():
                row = _cells(lines[i])
                rows.append((row + [""] * len(header))[: len(header)])
                i += 1
            blocks.append(table_block(header, rows))
            continue
        elif (item := _MD_ITEM.match(line)) is not None:
            flush()
            indent = 14 * (1 + len(item.group(1).replace("\t", "  ")) // 2)
            content = _plain(item.group(2))
            html = f'<p style="margin-left:{indent}pt">• {esc(content)}</p>'
            blocks.append(Block(html=html, text=f"• {content}"))
        elif not line.strip():
            flush()
        else:
            paragraph.append(line)
        i += 1
    flush()
    return blocks


def convert_markdown(data: bytes, options: ConvertOptions, progress: ProgressCallback) -> Converted:
    blocks = markdown_blocks(decode_text(data))
    if not blocks:
        raise DocumentNoTextError(detail="boş Markdown dosyası")
    progress(0.5, "Önizleme hazırlanıyor")
    pdf, pages = render_flow(blocks)
    return Converted("markdown", pdf, pages)


_DROP = re.compile(r"<(script|style|noscript|template|svg)\b.*?</\1\s*>", re.I | re.S)
_COMMENT = re.compile(r"<!--.*?-->", re.S)
_EXTERNAL = re.compile(r"<(img|link|iframe|video|audio|source)\b[^>]*>", re.I)


def convert_html(data: bytes, options: ConvertOptions, progress: ProgressCallback) -> Converted:
    markup = decode_text(data)
    markup = _EXTERNAL.sub("", _COMMENT.sub("", _DROP.sub("", markup)))
    pdf = _story_pdf(pymupdf.Story(markup, user_css=BASE_CSS))
    doc = pymupdf.open(stream=pdf, filetype="pdf")
    try:
        pages = [Page(number=i + 1, text=str(p.get_text())) for i, p in enumerate(doc)]
    finally:
        doc.close()
    if not any(p.text.strip() for p in pages):
        raise DocumentNoTextError(detail="boş HTML")
    progress(0.5, "Önizleme hazırlanıyor")
    return Converted("html", pdf, pages)


def _story_pdf(story: pymupdf.Story) -> bytes:
    out = io.BytesIO()
    writer = pymupdf.DocumentWriter(out)
    more = True
    while more:
        device = writer.begin_page(A4)
        more, _ = story.place(A4 + (MARGIN, MARGIN, -MARGIN, -MARGIN))
        story.draw(device)
        writer.end_page()
    writer.close()
    return out.getvalue()
