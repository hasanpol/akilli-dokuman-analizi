"""F10.3: çok biçimli yükleme servisi, dosya deposu ve şema göçü."""

import sqlite3
from collections.abc import Callable
from pathlib import Path

import pymupdf
import pytest
from doc_samples import OCR_TESSDATA, make_docx, make_pptx, make_xlsx, requires_ocr
from sqlalchemy import inspect

from app.core.config import Settings
from app.rag.ingestion import fingerprint, load_pdf
from app.services.ingestion import IngestionService
from app.storage.db import create_db_engine, init_db, make_session_factory
from app.storage.repositories.documents import DocumentRepository

ServiceFactory = Callable[..., IngestionService]


def test_word_belgesi_yuklenir_ve_dosyalari_saklanir(make_service: ServiceFactory) -> None:
    service = make_service()
    data = make_docx()
    messages: list[str] = []
    info = service.ingest(data, "yonetmelik.docx", lambda _r, m: messages.append(m))
    assert (info.kind, info.extension, info.page_count) == ("docx", ".docx", 2)
    # orijinal + önizleme PDF'i + sayfa metinleri
    assert service.files.original_path(info.id, ".docx").read_bytes() == data
    preview = pymupdf.open(stream=service.files.read(info.id), filetype="pdf")
    assert preview.page_count == 2
    pages = service.get_pages(info.id)
    assert "Sınıf: Çok tehlikeli · Eğitim: 16 · Muayene: 1" in pages[0].text
    chunks = service.get_chunks(info.id)
    assert {c.page for c in chunks} == {1, 2}
    assert any(m.startswith("sayfa ") for m in messages)
    # silme her dosyayı götürür
    service.delete(info.id)
    assert list(service.files.root.glob(f"{info.id}.*")) == []


def test_sunum_slayt_birimiyle_ilerler(make_service: ServiceFactory) -> None:
    service = make_service()
    messages: list[str] = []
    info = service.ingest(make_pptx(), "sunum.pptx", lambda _r, m: messages.append(m))
    assert info.kind == "pptx" and info.page_count == 2
    assert any(m.startswith("slayt ") for m in messages)
    assert "Konuşmacı notu" in service.get_pages(info.id)[0].text


def test_excel_ve_csv(make_service: ServiceFactory) -> None:
    service = make_service()
    info = service.ingest(make_xlsx(), "tablo.xlsx")
    assert info.kind == "xlsx"
    assert "Ay: Ocak" in service.get_pages(info.id)[0].text
    csv_info = service.ingest("Ad;Puan\nAli;90\n".encode("cp1254"), "puan.csv")
    assert csv_info.kind == "csv"
    assert "Ad: Ali · Puan: 90" in service.get_pages(csv_info.id)[0].text


def test_metinli_pdf_v20_ile_ayni(make_service: ServiceFactory, deneme_pdf: bytes) -> None:
    """Metinli PDF: sayfa metinleri load_pdf ile aynı, önizleme dosyanın kendisi, OCR yok."""
    service = make_service()
    info = service.ingest(deneme_pdf, "deneme.pdf")
    assert (info.kind, info.extension, info.ocr_pages, info.notes) == ("pdf", ".pdf", 0, ())
    assert service.files.read(info.id) == deneme_pdf
    assert service.get_pages(info.id) == load_pdf(deneme_pdf)
    # PDF'in orijinali ayrıca saklanmaz (önizlemenin kendisi)
    assert sorted(p.name for p in service.files.root.glob(f"{info.id}.*")) == [
        f"{info.id}.pages.json",
        f"{info.id}.pdf",
    ]


def test_reindex_saklanan_metni_kullanir(make_service: ServiceFactory) -> None:
    service = make_service()
    info = service.ingest(make_docx(), "yonetmelik.docx")
    changed = make_service(chunk_size=300)
    assert [d.id for d in changed.reindex()] == [info.id]
    assert changed.get(info.id).index_version == changed.index_version
    assert changed.get(info.id).kind == "docx"


def test_v20_dokumani_sayfa_dosyasi_olmadan_okunur(
    make_service: ServiceFactory, deneme_pdf: bytes
) -> None:
    """F10 öncesi yüklenen dokümanda .pages.json yok: metin PDF'ten okunur."""
    service = make_service()
    info = service.ingest(deneme_pdf, "deneme.pdf")
    service.files.pages_path(info.id).unlink()
    assert service.get_pages(info.id) == load_pdf(deneme_pdf)
    assert make_service(chunk_size=300).reindex()  # yeniden indeksleme de çalışır


@requires_ocr
def test_taranmis_pdf_ocr_ile_yuklenir(make_service: ServiceFactory, edge_case_dir: Path) -> None:
    service = make_service(tessdata_dir=OCR_TESSDATA)
    data = (edge_case_dir / "taranmis.pdf").read_bytes()
    messages: list[str] = []
    info = service.ingest(data, "taranmis.pdf", lambda _r, m: messages.append(m))
    assert (info.kind, info.ocr_pages) == ("pdf", 4)
    assert info.notes == ("Taranmış belge: 4 sayfanın tamamı OCR ile okundu.",)
    assert "LLM" in service.get_pages(info.id)[0].text
    assert any(m.startswith("OCR: sayfa") for m in messages)
    assert service.files.read(info.id) == data  # önizleme taranmış PDF'in kendisi


def test_eski_veritabani_acilista_guncellenir(tmp_path: Path, settings: Settings) -> None:
    """v2.0 şemasındaki (biçim sütunları olmayan) documents tablosu veri kaybetmeden güncellenir."""
    db = tmp_path / "eski.db"
    with sqlite3.connect(db) as connection:
        connection.execute(
            "CREATE TABLE documents (id VARCHAR(16) PRIMARY KEY, filename VARCHAR(255),"
            " size_bytes INTEGER, page_count INTEGER, chunk_count INTEGER, char_count INTEGER,"
            " status VARCHAR(16), index_version VARCHAR(32), created_at DATETIME)"
        )
        connection.execute(
            "INSERT INTO documents VALUES ('0123456789abcdef', 'eski.pdf', 10, 3, 5, 100,"
            " 'ready', 'abc', '2026-12-12 10:00:00')"
        )
    engine = create_db_engine(db)
    init_db(engine)
    init_db(engine)  # ikinci açılış: sütunlar zaten var, hata yok
    columns = {c["name"] for c in inspect(engine).get_columns("documents")}
    assert {"kind", "extension", "ocr_pages", "notes"} <= columns
    old = DocumentRepository(make_session_factory(engine)).get("0123456789abcdef")
    assert old is not None
    assert (old.filename, old.kind, old.extension, old.ocr_pages, old.notes) == (
        "eski.pdf",
        "pdf",
        ".pdf",
        0,
        (),
    )
    engine.dispose()


def test_ayni_icerik_farkli_ad(make_service: ServiceFactory) -> None:
    """Parmak izi içerikten: aynı Word dosyası iki kez eklenmez."""
    service = make_service()
    data = make_docx()
    service.ingest(data, "a.docx")
    with pytest.raises(Exception) as caught:
        service.ingest(data, "b.docx")
    assert getattr(caught.value, "code", "") == "DOCUMENT_EXISTS"
    assert fingerprint(data) == service.list_documents()[0].id
