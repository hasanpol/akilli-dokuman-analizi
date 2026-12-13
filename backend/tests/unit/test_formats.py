"""Çok biçimli doküman okuyucuları (F10.2). Örnek dosyalar test içinde üretilir.

OCR testleri dil dosyaları (C:\\AI\\tessdata) ve Arial yazı tipi varsa çalışır, yoksa atlanır.
"""

import datetime
import subprocess
from pathlib import Path
from typing import Any

import pymupdf
import pytest
from doc_samples import (
    OCR_TESSDATA,
    image_bytes,
    make_docx,
    make_pptx,
    make_xlsx,
    requires_ocr,
    text_image,
    text_pdf,
)
from PIL import Image

from app.core.errors import (
    DocumentEncryptedError,
    DocumentNoTextError,
    DocumentUnreadableError,
    LegacyFormatError,
    OcrUnavailableError,
    PdfUnreadableError,
    UnsupportedFileError,
)
from app.rag.ingestion import load_pdf
from app.rag.ingestion.formats import ConvertOptions, convert, is_supported
from app.rag.ingestion.formats import legacy as legacy_module
from app.rag.ingestion.formats.ocr import garbled_ratio, word_quality
from app.rag.ingestion.formats.render import Block, render_flow, table_block
from app.rag.ingestion.formats.sheets import cell_text
from app.rag.ingestion.formats.text import decode_text

TESSDATA = OCR_TESSDATA
NO_OCR = ConvertOptions(tessdata_dir=None)
OCR = ConvertOptions(tessdata_dir=TESSDATA)
needs_ocr = requires_ocr


# ---------------------------------------------------------------- biçim tespiti
def test_supported_extensions() -> None:
    for name in ["a.PDF", "b.docx", "c.pptx", "d.xlsx", "e.csv", "f.txt", "g.md", "h.png", "i.doc"]:
        assert is_supported(name), name
    assert not is_supported("x.zip")
    assert not is_supported("x")


def test_unknown_extension_is_rejected_unless_pdf_signature() -> None:
    with pytest.raises(UnsupportedFileError):
        convert(b"PK\x03\x04", "arsiv.zip", NO_OCR)
    result = convert(text_pdf("uzantısız PDF"), "dosya", NO_OCR)
    assert result.kind == "pdf"


def test_encrypted_office_file() -> None:
    ole = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 512 + "EncryptedPackage".encode("utf-16-le")
    with pytest.raises(DocumentEncryptedError):
        convert(ole, "gizli.docx", NO_OCR)


def test_corrupt_office_file() -> None:
    for name in ["bozuk.docx", "bozuk.pptx", "bozuk.xlsx"]:
        with pytest.raises(DocumentUnreadableError):
            convert(b"PK\x03\x04 bozuk", name, NO_OCR)


def test_legacy_without_libreoffice_says_what_to_do(tmp_path: Path) -> None:
    options = ConvertOptions(libreoffice_path=tmp_path / "yok.exe")
    with pytest.raises(LegacyFormatError) as caught:
        convert(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 600, "eski.docx", options)
    assert ".docx" in caught.value.user_message
    assert ".doc)" in caught.value.user_message


def test_legacy_conversion_uses_libreoffice(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    soffice = tmp_path / "soffice.exe"
    soffice.write_bytes(b"")
    calls: list[list[str]] = []

    def fake_run(command: list[str], **_: Any) -> subprocess.CompletedProcess[bytes]:
        calls.append(command)
        out = Path(command[command.index("--outdir") + 1])
        out.mkdir(parents=True)
        (out / "belge.docx").write_bytes(make_docx())
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(legacy_module.subprocess, "run", fake_run)
    result = convert(b"eski word", "rapor.doc", ConvertOptions(libreoffice_path=soffice))
    assert result.kind == "docx"
    assert "--headless" in calls[0] and "docx" in calls[0]
    assert any("LibreOffice" in note for note in result.notes)


# ---------------------------------------------------------------- PDF
def test_text_pdf_is_identical_to_v2_loader() -> None:
    """Metinli PDF'in metni v2.0'daki load_pdf ile birebir aynı (kalite kapısı korunur)."""
    data = text_pdf("Birinci sayfa metni burada.", "İkinci sayfa: ücret 5000 TL.")
    result = convert(data, "a.pdf", OCR)
    assert result.pdf == data
    assert result.pages == load_pdf(data)
    assert result.ocr_pages == []
    assert result.notes == []


def test_fake_pdf_keeps_old_error() -> None:
    with pytest.raises(PdfUnreadableError):
        convert(b"<html>web sayfasi</html>", "sahte.pdf", NO_OCR)


def test_scanned_pdf_without_ocr_says_how_to_install() -> None:
    document = pymupdf.open()
    page = document.new_page()
    page.insert_image(page.rect, stream=image_bytes(Image.new("RGB", (200, 200), "gray")))
    with pytest.raises(OcrUnavailableError) as caught:
        convert(document.tobytes(), "tarama.pdf", NO_OCR)
    assert "setup-ocr.ps1" in caught.value.user_message


@needs_ocr
def test_mixed_pdf_ocrs_only_scanned_pages() -> None:
    document = pymupdf.open()
    document.new_page().insert_text((72, 72), "Metinli sayfa: sözleşme bedeli 5000 TL.")
    scanned = document.new_page()
    picture = text_image(["İkinci sayfa taranmış.", "Ceza bedeli 750 TL'dir."], (1654, 2339))
    scanned.insert_image(scanned.rect, stream=image_bytes(picture))
    result = convert(document.tobytes(), "karisik.pdf", OCR)
    assert result.ocr_pages == [2]
    assert "5000" in result.pages[0].text
    assert "Ceza bedeli 750" in result.pages[1].text
    assert "1 / 2 sayfa" in result.notes[0]


@needs_ocr
def test_taranmis_sayfalar_paralel_okunur_metin_ayni(monkeypatch: pytest.MonkeyPatch) -> None:
    """F11.3: 3+ taranmış sayfa süreç havuzunda okunur; sonuç sırayla okumayla birebir aynı."""
    from app.rag.ingestion.formats import ocr as ocr_module

    document = pymupdf.open()
    for number in range(1, 4):
        page = document.new_page()
        picture = text_image([f"Sayfa {number} taranmış.", f"Tutar {number}00 TL."], (1654, 2339))
        page.insert_image(page.rect, stream=image_bytes(picture))
    data = document.tobytes()
    monkeypatch.setattr(ocr_module, "PARALLEL_MIN_PAGES", 999)
    serial = convert(data, "tarama.pdf", OCR)
    monkeypatch.setattr(ocr_module, "PARALLEL_MIN_PAGES", 3)
    monkeypatch.setattr(ocr_module, "ocr_workers", lambda: 2)
    parallel = convert(data, "tarama.pdf", OCR)
    assert parallel.ocr_pages == serial.ocr_pages == [1, 2, 3]
    assert [p.text for p in parallel.pages] == [p.text for p in serial.pages]
    assert "Tutar 300 TL" in parallel.pages[2].text


# ---------------------------------------------------------------- görüntü
def test_image_without_ocr_is_rejected() -> None:
    with pytest.raises(OcrUnavailableError):
        convert(image_bytes(Image.new("RGB", (50, 50), "white")), "foto.png", NO_OCR)


def test_broken_image_is_rejected() -> None:
    with pytest.raises(DocumentUnreadableError):
        convert(b"\x89PNG bozuk", "foto.png", OCR if TESSDATA.is_dir() else NO_OCR)


@needs_ocr
@pytest.mark.parametrize("angle", [0, 90, 180, 270])
def test_image_ocr_reads_turkish_in_any_orientation(angle: int) -> None:
    lines = ["KİRA SÖZLEŞMESİ", "Aylık kira bedeli 12.500 TL olarak belirlenmiştir.", "Şirket"]
    image = text_image(lines).rotate(angle, expand=True)
    result = convert(image_bytes(image), "tarama.png", OCR)
    assert result.kind == "image"
    assert "Aylık kira bedeli 12.500 TL" in result.pages[0].text
    assert result.ocr_pages == [1]


@needs_ocr
def test_multipage_tiff_and_webp() -> None:
    frames = [text_image([f"Sayfa {i + 1}: öğrenci sayısı {i + 5}."]) for i in range(3)]
    tiff = image_bytes(frames[0], "TIFF", save_all=True, append_images=frames[1:])
    result = convert(tiff, "cok.tiff", OCR)
    assert [p.number for p in result.pages] == [1, 2, 3]
    assert "öğrenci sayısı 7" in result.pages[2].text
    webp = convert(image_bytes(frames[0], "WEBP"), "foto.webp", OCR)
    assert "öğrenci sayısı 5" in webp.pages[0].text


# ---------------------------------------------------------------- Word
def test_docx_structure_tables_and_page_break() -> None:
    result = convert(make_docx(), "yonetmelik.docx", NO_OCR)
    assert result.kind == "docx"
    assert len(result.pages) == 2  # elle konan sayfa sonu
    first, second = result.pages[0].text, result.pages[1].text
    assert "İş Sağlığı Yönetmeliği" in first
    assert "• Eğitim yılda bir kez verilir." in first
    assert "Sınıf: Çok tehlikeli · Eğitim: 16 · Muayene: 1" in first
    assert first.count("Birleşik başlık") == 1  # birleştirilmiş hücre bir kez
    assert "İkinci Bölüm" in second and "risk değerlendirmesi" in second
    preview = pymupdf.open(stream=result.pdf, filetype="pdf")
    assert preview.page_count == 2


# ---------------------------------------------------------------- PowerPoint
def test_pptx_one_page_per_slide_with_notes_chart_group_table() -> None:
    result = convert(make_pptx(), "sunum.pptx", NO_OCR)
    assert result.kind == "pptx"
    assert len(result.pages) == 2
    assert pymupdf.open(stream=result.pdf, filetype="pdf").page_count == 2
    assert "Toplam bütçe 250.000 TL." in result.pages[0].text
    assert "Konuşmacı notu: Riskleri anlat." in result.pages[0].text
    second = result.pages[1].text
    assert "Grafik: Gelir 2026" in second
    assert "Gelir: Ocak 120, Şubat 140.5" in second
    assert "Hedef %20 büyüme" in second
    assert "Kalem: Donanım · Tutar: 40.000 TL" in second


@needs_ocr
def test_pptx_picture_text_is_ocrd() -> None:
    picture = image_bytes(text_image(["Ekran görüntüsü: kâr 3,2 milyon TL"]))
    result = convert(make_pptx(picture), "sunum.pptx", OCR)
    assert "3,2 milyon TL" in result.pages[1].text
    assert "1 resimdeki yazı OCR ile okundu." in result.notes


# ---------------------------------------------------------------- Excel / CSV
def test_xlsx_rows_with_headers_dates_percent_and_sheets() -> None:
    result = convert(make_xlsx(), "tablo.xlsx", NO_OCR)
    assert result.kind == "xlsx"
    assert len(result.pages) == 2  # boş sayfa atlanır
    first = result.pages[0].text
    assert first.startswith("Çalışma sayfası: Satışlar · satır 2–4")
    assert "Ay: Ocak · Tarih: 15.01.2026 · Tutar: 2000 · Oran: %15" in first
    assert "Ad: Ayşe · Görev: Mühendis" in result.pages[1].text


def test_xlsx_paging_and_row_limit() -> None:
    options = ConvertOptions(table_max_rows=26, table_rows_per_page=10)
    result = convert(make_xlsx(rows=100), "buyuk.xlsx", options)
    satislar = [p for p in result.pages if "Satışlar" in p.text]
    assert len(satislar) == 3  # 25 veri satırı / 10
    assert "satır 22–26" in satislar[-1].text
    assert any("ilk 26 satırı" in note for note in result.notes)


def test_csv_semicolon_windows_1254() -> None:
    data = "Şehir;Nüfus;Bölge\nAdana;2270298;Akdeniz\nİzmir;4479525;Ege\n".encode("cp1254")
    result = convert(data, "iller.csv", NO_OCR)
    assert "Şehir: İzmir · Nüfus: 4479525 · Bölge: Ege" in result.pages[0].text


def test_cell_text_formats() -> None:
    assert cell_text(None) == ""
    assert cell_text(True) == "Evet"
    assert cell_text(3.0) == "3"
    assert cell_text(0.255, "0.0%") == "%25.5"
    assert cell_text(datetime.datetime(2026, 12, 13, 14, 30)) == "13.12.2026 14:30"
    assert cell_text("  çok   boşluk ") == "çok boşluk"


# ---------------------------------------------------------------- metin / Markdown / HTML
@pytest.mark.parametrize(
    "data",
    [
        "Türkçe: ığüşöç İĞÜŞÖÇ".encode(),
        "Türkçe: ığüşöç İĞÜŞÖÇ".encode("utf-8-sig"),
        "Türkçe: ığüşöç İĞÜŞÖÇ".encode("cp1254"),
        "Türkçe: ığüşöç İĞÜŞÖÇ".encode("utf-16"),
        "Türkçe: ığüşöç İĞÜŞÖÇ".encode("utf-16-le"),
    ],
)
def test_decode_text_encodings(data: bytes) -> None:
    assert decode_text(data) == "Türkçe: ığüşöç İĞÜŞÖÇ"


def test_text_file_paragraphs_and_rejections() -> None:
    result = convert("Başlık\n\nİkinci paragraf.\r\nAlt satır.".encode(), "not.txt", NO_OCR)
    assert result.pages[0].text == "Başlık\nİkinci paragraf.\nAlt satır."
    with pytest.raises(DocumentUnreadableError):
        convert(bytes(range(256)) * 10, "ikili.txt", NO_OCR)
    with pytest.raises(DocumentNoTextError):
        convert(b" \n\n ", "bos.txt", NO_OCR)


def test_markdown_blocks() -> None:
    source = (
        "# Proje\n\nBu **önemli** bir [bağlantı](http://x).\n\n- bir\n- iki\n\n"
        "| Ad | Puan |\n|---|---:|\n| Ali | 90 |\n\n```\nkod satırı\n```\n"
    )
    text = convert(source.encode(), "not.md", NO_OCR).pages[0].text
    assert text.splitlines() == [
        "Proje",
        "Bu önemli bir bağlantı.",
        "• bir",
        "• iki",
        "Ad: Ali · Puan: 90",
        "kod satırı",
    ]


def test_html_drops_scripts() -> None:
    page = (
        "<html><head><script>alert('x')</script><style>p{}</style></head>"
        "<body><h1>Başlık</h1><p>Gövde metni</p></body></html>"
    )
    result = convert(page.encode(), "sayfa.html", NO_OCR)
    assert "Gövde metni" in result.pages[0].text
    assert "alert" not in result.pages[0].text


# ---------------------------------------------------------------- dizgi ve OCR yardımcıları
def test_render_flow_maps_table_rows_to_their_pages() -> None:
    rows = [[f"satır {i}", str(i)] for i in range(150)]
    pdf, pages = render_flow(
        [Block(html="<h1>Rapor</h1>", text="Rapor"), table_block(["Ad", "No"], rows)]
    )
    preview = pymupdf.open(stream=pdf, filetype="pdf")
    assert preview.page_count == len(pages) > 1
    for page in pages:  # aramaya giden her satır, önizlemede aynı sayfada görünüyor
        shown = " ".join(preview[page.number - 1].get_text().split())
        for line in page.text.splitlines()[1:]:
            assert line.split(" · ")[0].removeprefix("Ad: ") in shown


def test_quality_measures() -> None:
    assert word_quality("Aylık kira bedeli 12.500 TL olarak belirlenmiştir.") > 0.8
    assert word_quality('"JİIPJA 11g 1ssIns SLUSS)ZOS Üİplejn) yijAe oyzodeQ') < 0.5
    assert word_quality("2.270.298 4.479.525") == 0.0
    assert garbled_ratio("\ue000\ue001\ue002 abc") == 0.5
    assert garbled_ratio("normal metin") == 0.0
