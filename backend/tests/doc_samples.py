"""Testler için örnek dokümanlar (F10): kodla üretilir, depoya ikili dosya girmez.

Word, PowerPoint, Excel ve resimli örnekler birim, entegrasyon ve API testlerinde ortak.
"""

import datetime
import io
from pathlib import Path
from typing import Any

import docx
import pymupdf
import pytest
from openpyxl import Workbook
from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from pptx.util import Inches

ARIAL = Path("C:/Windows/Fonts/arial.ttf")
# OCR dil dosyaları (scripts/setup-ocr.ps1). Yoksa OCR testleri atlanır.
OCR_TESSDATA = Path("C:/AI/tessdata")
requires_ocr = pytest.mark.skipif(
    not (OCR_TESSDATA / "tur.traineddata").is_file() or not ARIAL.is_file(),
    reason="OCR dil dosyaları ya da Arial yok (scripts\\setup-ocr.ps1)",
)


def text_image(lines: list[str], size: tuple[int, int] = (1600, 700)) -> Image.Image:
    image = Image.new("RGB", size, "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(str(ARIAL), 40)
    for i, line in enumerate(lines):
        draw.text((70, 70 + i * 70), line, fill="black", font=font)
    return image


def image_bytes(image: Image.Image, fmt: str = "PNG", **kwargs: Any) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, fmt, **kwargs)
    return buffer.getvalue()


def make_docx() -> bytes:
    document = docx.Document()
    document.add_heading("İş Sağlığı Yönetmeliği", 0)
    document.add_heading("Birinci Bölüm", 1)
    document.add_paragraph("Bu yönetmeliğin amacı çalışanları korumaktır.")
    document.add_paragraph("Eğitim yılda bir kez verilir.", style="List Bullet")
    table = document.add_table(rows=3, cols=3)
    cells = [
        ["Sınıf", "Eğitim", "Muayene"],
        ["Az tehlikeli", "8", "5"],
        ["Çok tehlikeli", "16", "1"],
    ]
    for r, row in enumerate(cells):
        for c, value in enumerate(row):
            table.cell(r, c).text = value
    merged = document.add_table(rows=2, cols=2)
    merged.cell(0, 0).merge(merged.cell(0, 1)).text = "Birleşik başlık"
    merged.cell(1, 0).text = "sol"
    merged.cell(1, 1).text = "sağ"
    document.add_page_break()
    document.add_heading("İkinci Bölüm", 1)
    document.add_paragraph("İşveren risk değerlendirmesi yapar.")
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def make_pptx(picture: bytes | None = None) -> bytes:
    presentation = Presentation()
    first = presentation.slides.add_slide(presentation.slide_layouts[1])
    first.shapes.title.text = "Bütçe"
    first.placeholders[1].text = "Toplam bütçe 250.000 TL."
    first.notes_slide.notes_text_frame.text = "Riskleri anlat."
    second = presentation.slides.add_slide(presentation.slide_layouts[5])
    second.shapes.title.text = "Sonuçlar"
    data = CategoryChartData()
    data.categories = ["Ocak", "Şubat"]
    data.add_series("Gelir", (120, 140.5))
    chart = second.shapes.add_chart(
        XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(1), Inches(1.5), Inches(4), Inches(3), data
    ).chart
    chart.has_title = True
    chart.chart_title.text_frame.text = "Gelir 2026"
    group = second.shapes.add_group_shape()
    group.shapes.add_textbox(
        Inches(5), Inches(2), Inches(3), Inches(1)
    ).text_frame.text = "Hedef %20 büyüme"
    table = second.shapes.add_table(2, 2, Inches(1), Inches(5), Inches(4), Inches(1)).table
    for r, row in enumerate([["Kalem", "Tutar"], ["Donanım", "40.000 TL"]]):
        for c, value in enumerate(row):
            table.cell(r, c).text = value
    if picture:
        second.shapes.add_picture(io.BytesIO(picture), Inches(5), Inches(4), Inches(4))
    buffer = io.BytesIO()
    presentation.save(buffer)
    return buffer.getvalue()


def make_xlsx(rows: int = 3) -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    assert sheet is not None
    sheet.title = "Satışlar"
    sheet.append(["Ay", "Tarih", "Tutar", "Oran"])
    for i in range(rows):
        sheet.append(["Ocak", datetime.datetime(2026, 1, 15), 1000 * (i + 1), 0.15])
        sheet.cell(row=i + 2, column=4).number_format = "0%"
    other = workbook.create_sheet("Personel")
    other.append(["Ad", "Görev"])
    other.append(["Ayşe", "Mühendis"])
    workbook.create_sheet("Boş")
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def text_pdf(*pages: str) -> bytes:
    document = pymupdf.open()
    for text in pages:
        document.new_page().insert_text((72, 72), text)
    data: bytes = document.tobytes()
    return data
