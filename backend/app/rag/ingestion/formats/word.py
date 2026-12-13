"""Word (.docx) okuyucusu (F10.2, PLAN K-30).

python-docx belgeyi gövde sırasıyla gezer: paragraf ve tablo. Her biri bir blok olur.
  - Başlık stilleri (Heading/Başlık/Title, ya da ana hat düzeyi) önizlemede başlık olur.
  - Numaralı/madde işaretli paragraflar "• " ile, düzeyine göre girintili.
  - Tablolar gerçek tablo olarak çizilir; aramaya her satır başlıklarıyla gider. Yatay
    birleştirilmiş hücre python-docx'te her sütunda tekrar eder; aynı hücre bir kez yazılır.
  - Metin kutuları (w:txbxContent) paragraf metnine dahil değildir, ayrıca okunur. Word
    uyumluluk için kutuyu iki kez saklar (mc:Choice ve mc:Fallback); yalnız biri okunur.
  - Elle konan sayfa sonu (Ctrl+Enter) önizlemede de yeni sayfa başlatır.
  - Resimlerdeki yazı OCR ile okunur (office_images).
Üst/alt bilgi (her sayfada tekrar eden logo, sayfa numarası) aramaya alınmaz.
"""

import io
import zipfile

import docx
from docx.opc.exceptions import PackageNotFoundError
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph

from app.core.errors import DocumentUnreadableError
from app.rag.ingestion.formats.base import Converted, ConvertOptions, ProgressCallback
from app.rag.ingestion.formats.office_images import ImageReader
from app.rag.ingestion.formats.render import Block, esc, paragraph_html, render_flow, table_block

_HEADING_PREFIXES = ("heading", "başlık", "baslik", "title", "konu başlığı")
_BLIP = qn("a:blip")
_EMBED = qn("r:embed")
_FALLBACK = "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback"


def _heading_level(paragraph: Paragraph) -> int:
    """0: başlık değil; 1–6: başlık düzeyi."""
    name = (paragraph.style.name if paragraph.style is not None else "") or ""
    lowered = name.lower()
    if lowered.startswith("title") or lowered == "konu başlığı":
        return 1
    if lowered.startswith(_HEADING_PREFIXES):
        digits = "".join(ch for ch in name if ch.isdigit())
        return min(int(digits), 6) if digits else 2
    p_pr = paragraph._p.pPr
    outline = p_pr.find(qn("w:outlineLvl")) if p_pr is not None else None
    if outline is not None:
        return min(int(outline.get(qn("w:val"), "0")) + 1, 6)
    return 0


def _list_level(paragraph: Paragraph) -> int | None:
    p_pr = paragraph._p.pPr
    num_pr = p_pr.find(qn("w:numPr")) if p_pr is not None else None
    if num_pr is None:
        # "List Bullet" gibi stillerde numara paragrafta değil stilde tanımlıdır.
        name = (paragraph.style.name if paragraph.style is not None else "") or ""
        return 0 if name.lower().startswith(("list", "liste")) else None
    ilvl = num_pr.find(qn("w:ilvl"))
    return int(ilvl.get(qn("w:val"), "0")) if ilvl is not None else 0


def _textbox_text(paragraph: Paragraph) -> str:
    parts = []
    for box in paragraph._p.iter(qn("w:txbxContent")):
        if any(anc.tag == _FALLBACK for anc in box.iterancestors()):
            continue  # aynı kutunun eski Word için saklanan kopyası
        text = "\n".join(
            "".join(t.text or "" for t in p.iter(qn("w:t"))) for p in box.iter(qn("w:p"))
        ).strip()
        if text:
            parts.append(text)
    return "\n".join(parts)


def _page_break(paragraph: Paragraph) -> tuple[bool, bool]:
    """(önce, sonra): paragraf yeni sayfada mı başlıyor / ondan sonra yeni sayfa mı var."""
    p_pr = paragraph._p.pPr
    before = p_pr is not None and p_pr.find(qn("w:pageBreakBefore")) is not None
    after = False
    seen_text = False
    for element in paragraph._p.iter(qn("w:t"), qn("w:br")):
        if element.tag == qn("w:t") and (element.text or "").strip():
            seen_text = True
        elif element.tag == qn("w:br") and element.get(qn("w:type")) == "page":
            if seen_text:
                after = True
            else:
                before = True
    return before, after


def _unique_cells(row: object) -> list[str]:
    cells = []
    seen: set[int] = set()
    for cell in row.cells:  # type: ignore[attr-defined]
        if id(cell._tc) in seen:
            continue
        seen.add(id(cell._tc))
        cells.append(" ".join(cell.text.split()))
    return cells


def _table(table: Table) -> Block | None:
    rows = [_unique_cells(r) for r in table.rows]
    rows = [r for r in rows if any(c for c in r)]
    if not rows:
        return None
    width = max(len(r) for r in rows)
    rows = [r + [""] * (width - len(r)) for r in rows]
    if width == 1:  # tek sütunlu "tablo" çoğu zaman çerçeveli bir metindir
        text = "\n".join(r[0] for r in rows)
        return Block(html=paragraph_html(text), text=text)
    return table_block(rows[0], rows[1:])


def convert_docx(data: bytes, options: ConvertOptions, progress: ProgressCallback) -> Converted:
    try:
        document = docx.Document(io.BytesIO(data))
    except (PackageNotFoundError, zipfile.BadZipFile, KeyError, ValueError) as exc:
        raise DocumentUnreadableError(detail=f"docx: {type(exc).__name__}: {exc}") from exc

    images = ImageReader(options)
    related = document.part.related_parts
    blocks: list[Block] = []
    break_next = False
    items = list(document.iter_inner_content())
    for position, item in enumerate(items):
        if position % 50 == 0:
            progress(0.8 * position / max(len(items), 1), "Word belgesi okunuyor")
        if isinstance(item, Table):
            block = _table(item)
            if block is not None:
                block.page_break_before = break_next
                break_next = False
                blocks.append(block)
            continue
        paragraph = item
        before, after = _page_break(paragraph)
        text = paragraph.text.strip()
        extra = _textbox_text(paragraph)
        new_blocks: list[Block] = []
        if text:
            level = _heading_level(paragraph)
            list_level = _list_level(paragraph)
            if level:
                tag = f"h{min(level, 6)}"
                new_blocks.append(Block(html=f"<{tag}>{esc(text)}</{tag}>", text=text))
            elif list_level is not None:
                indent = 14 * (list_level + 1)
                html = f'<p style="margin-left:{indent}pt">• {esc(text)}</p>'
                new_blocks.append(Block(html=html, text=f"• {text}"))
            else:
                new_blocks.append(Block(html=paragraph_html(text), text=text))
        if extra:
            new_blocks.append(Block(html=paragraph_html(extra, "p", "ocr"), text=extra))
        for blip in paragraph._p.iter(_BLIP):
            part = related.get(blip.get(_EMBED, ""))
            blob = getattr(part, "blob", None)
            ocr_text = images.text_of(blob) if blob else ""
            if ocr_text:
                html = paragraph_html("[Resimdeki yazı]\n" + ocr_text, "p", "ocr")
                new_blocks.append(Block(html=html, text=ocr_text))
        if new_blocks:
            new_blocks[0].page_break_before = before or break_next
            break_next = False
            blocks.extend(new_blocks)
        if after or (before and not new_blocks):
            break_next = True

    progress(0.85, "Önizleme hazırlanıyor")
    pdf, pages = render_flow(blocks)
    return Converted("docx", pdf, pages, notes=images.notes())
