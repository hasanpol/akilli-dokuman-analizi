"""ÇÜ mevzuat testi betikleri (F13): belge listesi, senaryo okuma, kayıt ve Excel yazımı."""

from pathlib import Path
from typing import Any

import openpyxl
import pymupdf
import pytest

from eval.runners.mevzuat import document_links, file_name
from eval.runners.referans import APPROVALS, quote_problems, write_review
from eval.runners.senaryo import (
    MAIN_SHEET,
    TURNS_SHEET,
    append_record,
    fill_workbook,
    load_scenarios,
    parse_overrides,
    read_records,
)

HEADER = [
    "Test ID", "Alan", "Kategori", "Soru / konuşma", "Test türü",
    "Ajan cevabı", "Ajan kaynakları", "Sonuç", "Puan (0–100)", "Süre (sn)", "Token",
]  # fmt: skip


@pytest.fixture
def workbook(tmp_path: Path) -> Path:
    book = openpyxl.Workbook()
    sheet = book.active
    sheet.title = MAIN_SHEET
    sheet.append(HEADER)
    sheet.append(["P01", "Personel", "Atama", "Şartlar neler?", "Doğrudan"])
    sheet.append(["MT01", "Öğrenci", "Geçiş", "1. Bir\n2. İki", "Çok turlu"])
    turns = book.create_sheet(TURNS_SHEET)
    turns.append(["Test ID", "Tur", "Kullanıcı mesajı", "Ajan cevabı", "Not"])
    turns.append(["MT01", 2, "İki"])
    turns.append(["MT01", 1, "Bir"])
    path = tmp_path / "test.xlsx"
    book.save(path)
    return path


def _turn(answer: str, citations: list[int]) -> dict[str, Any]:
    return {
        "answer": answer,
        "citations": citations,
        "sources": [
            {"n": 1, "filename": "A Yönergesi.pdf", "page": 3},
            {"n": 2, "filename": "B.pdf", "page": 1},
        ],
        "metrics": {"total_ms": 1500, "prompt_tokens": 100, "completion_tokens": 20},
    }


def test_document_links_skips_menu_and_duplicates() -> None:
    base = "http://genelsekreterlik.cu.edu.tr/storage/MEVZUAT/"
    html = (
        f'<a href="{base}Kurulu%C5%9F%20Kanunu.pdf">Kuruluş Kanunu</a>'
        f'<a href="{base}a.pdf"> Çukurova  Üniversitesi <b>A</b> Yönergesi</a>'
        f'<a href="{base}a.pdf">A (tekrar)</a>'
        '<a href="/cu/mevzuat">Mevzuat</a><a href="https://baska.example/storage/x.pdf">X</a>'
    )
    assert document_links(html) == [
        (base.replace("http:", "https:") + "a.pdf", "Çukurova Üniversitesi A Yönergesi")
    ]


def test_file_name_is_readable_and_safe() -> None:
    assert file_name("Çukurova Üniversitesi 50/D: Usul") == "50 D Usul.pdf"
    assert file_name("Çukuova Üniversitesi Staj Yönergesi") == "Staj Yönergesi.pdf"
    assert len(file_name("kelime " * 60)) <= 124


def test_scenarios_take_turns_in_order(workbook: Path) -> None:
    single, multi = load_scenarios(workbook)
    assert (single.id, single.messages) == ("P01", ["Şartlar neler?"])
    assert (multi.id, multi.messages) == ("MT01", ["Bir", "İki"])


def test_records_survive_a_half_written_line(tmp_path: Path) -> None:
    path = tmp_path / "k.jsonl"
    append_record(path, {"id": "P01"})
    with path.open("a", encoding="utf-8") as f:
        f.write('{"id": "P02", "tur')  # koşu tam burada kesildi
    append_record(path, {"id": "P03"})
    assert list(read_records(path)) == ["P01", "P03"]


def test_fill_workbook_writes_copy_only(workbook: Path, tmp_path: Path) -> None:
    before = workbook.read_bytes()
    target = tmp_path / "out" / "dolu.xlsx"
    records = {
        "P01": {"turns": [_turn("=Evet [1]", [1])]},
        "MT01": {"turns": [_turn("İlk", []), _turn("Son [2]", [2])]},
    }
    assert fill_workbook(workbook, target, records) == 2
    assert workbook.read_bytes() == before

    book = openpyxl.load_workbook(target)
    rows = list(book[MAIN_SHEET].iter_rows(min_row=2, values_only=True))
    assert rows[0][5:] == ("=Evet [1]", "[1] A Yönergesi, s. 3", None, None, 1.5, 120)
    assert book[MAIN_SHEET]["F2"].data_type == "s"  # formül değil, metin
    assert rows[1][5] == "Tur 1:\nİlk\n\nTur 2:\nSon [2]"
    assert "atıf yok" in rows[1][6]
    assert rows[1][9:] == (3.0, 240)
    assert [r[3] for r in book[TURNS_SHEET].iter_rows(min_row=2, values_only=True)] == [
        "Son [2]",
        "İlk",
    ]
    with pytest.raises(ValueError, match="üstüne yazılmaz"):
        fill_workbook(workbook, workbook, records)


def test_parse_overrides() -> None:
    assert parse_overrides(["top_k=8", "embed_query_prefix=a=b"]) == {
        "top_k": "8",
        "embed_query_prefix": "a=b",
    }
    with pytest.raises(SystemExit):
        parse_overrides(["top_k"])


def _reference(page: int, quote: str) -> dict[str, Any]:
    return {
        "id": "P01",
        "cevap": "En az 7 gün.",
        "kaynaklar": [{"dosya": "A", "sayfa": page, "madde": "Md. 1", "alinti": quote}],
        "zorunlu": ["7 gün"],
        "yasak": [],
        "cevaplanabilir": "Evet",
        "not": "",
    }


def test_quotes_must_be_on_the_stated_page(tmp_path: Path) -> None:
    with pymupdf.open() as document:
        document.new_page().insert_text((72, 72), "en az 7 gun\nsure verilir")
        document.new_page()
        document.save(tmp_path / "A.pdf")
    quote = "7 gun sure"  # satır sonu farkı sorun değil
    assert quote_problems(_reference(1, quote), tmp_path) == []
    assert "alıntı sayfada yok" in quote_problems(_reference(2, quote), tmp_path)[0]
    assert "alıntı sayfada yok" in quote_problems(_reference(9, quote), tmp_path)[0]
    assert "belge yok" in quote_problems(_reference(1, quote), tmp_path / "bos")[0]


def test_review_sheet_leaves_approval_to_the_user(tmp_path: Path) -> None:
    target = tmp_path / "kontrol.xlsx"
    write_review([_reference(1, "7 gun")], {"P01": "Süre kaç gün?"}, target)
    sheet = openpyxl.load_workbook(target).active
    header, row = sheet.iter_rows(values_only=True)
    assert row[:3] == ("P01", "Süre kaç gün?", "En az 7 gün.")
    assert row[header.index("Onay")] is None
    (validation,) = sheet.data_validations.dataValidation
    assert all(choice in validation.formula1 for choice in APPROVALS)
    assert str(validation.sqref) == "J2"
