"""Referans cevaplar (F13.4): alıntı denetimi ve kullanıcının onaylayacağı kontrol tablosu.

Taslaklar eval/datasets/mevzuat/referans/*.json dosyalarında durur (git dışı: cevap anahtarı).
Her taslağın kaynağında belgeden kısa bir alıntı vardır.

  check   Her alıntının, söylenen belgenin söylenen sayfasında birebir geçtiğini denetler.
  review  Denetimden geçen taslakları kontrol tablosuna yazar (results/mevzuat/). Kullanıcı
          "Onay" ve "Senin notun" sütunlarını doldurur; puanlama onaylı satırlarla yapılır.

Kullanım (proje kökünde):
  backend\\.venv\\Scripts\\python -m eval.runners.referans check
  backend\\.venv\\Scripts\\python -m eval.runners.referans review --group personel
"""

import argparse
import json
import sys
from collections.abc import Sequence
from functools import cache
from pathlib import Path
from typing import Any

import openpyxl
import pymupdf
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from eval.runners.mevzuat import MEVZUAT_DIR
from eval.runners.senaryo import EXCEL_DIR, load_scenarios

REFERENCE_DIR = MEVZUAT_DIR / "referans"
APPROVALS = ("Onaylandı", "Düzeltilsin", "Emin değilim")
# (başlık, sütun genişliği)
REVIEW_COLUMNS = (
    ("Test ID", 8),
    ("Soru", 38),
    ("Referans cevap (taslak)", 70),
    ("Nereden (belge, madde, sayfa)", 42),
    ("Belgedeki ifade", 50),
    ("Cevapta mutlaka olmalı", 34),
    ("Cevapta olmamalı", 34),
    ("Belgelerde cevabı var mı?", 13),
    ("Dikkat", 40),
    ("Onay", 14),
    ("Senin notun", 36),
)


def load_references(group: str | None = None) -> list[dict[str, Any]]:
    paths = sorted(REFERENCE_DIR.glob(f"{group or '*'}.json"))
    return [item for path in paths for item in json.loads(path.read_text(encoding="utf-8"))]


def squeeze(text: str) -> str:
    """Boşluk ve satır sonu farkını yok sayar (PDF satırları kelime ortasında bölünebiliyor)."""
    return "".join(text.split())


@cache
def page_text(path: Path, page: int) -> str:
    with pymupdf.open(path) as document:
        return squeeze(document[page - 1].get_text()) if 1 <= page <= len(document) else ""


def quote_problems(reference: dict[str, Any], directory: Path = MEVZUAT_DIR) -> list[str]:
    problems = []
    for source in reference["kaynaklar"]:
        path = directory / f"{source['dosya']}.pdf"
        where = f"{reference['id']}: {source['dosya'][:50]} s. {source['sayfa']}"
        if not path.exists():
            problems.append(f"{where} — belge yok")
        elif squeeze(source["alinti"]) not in page_text(path, source["sayfa"]):
            problems.append(f"{where} — alıntı sayfada yok: {source['alinti']!r}")
    return problems


def check(references: Sequence[dict[str, Any]]) -> int:
    """Sorun sayısını döner."""
    problems = [p for reference in references for p in quote_problems(reference)]
    if problems:
        print("\n".join(problems))
    quotes = sum(len(r["kaynaklar"]) for r in references)
    print(f"{len(references)} taslak, {quotes} alıntı, {len(problems)} sorun")
    return len(problems)


def write_review(
    references: Sequence[dict[str, Any]], questions: dict[str, str], target: Path
) -> None:
    book = openpyxl.Workbook()
    sheet = book.active
    sheet.title = "Kontrol"
    sheet.append([name for name, _ in REVIEW_COLUMNS])
    for reference in references:
        sources = reference["kaynaklar"]
        sheet.append(
            [
                reference["id"],
                questions[reference["id"]],
                reference["cevap"],
                "\n".join(f"• {s['dosya']}, {s['madde']}, s. {s['sayfa']}" for s in sources),
                "\n".join(f"• “{s['alinti']}”" for s in sources),
                "\n".join(f"• {text}" for text in reference["zorunlu"]),
                "\n".join(f"• {text}" for text in reference["yasak"]),
                reference["cevaplanabilir"],
                reference["not"],
            ]
        )
    header = PatternFill("solid", fgColor="1F4E78")
    to_fill = PatternFill("solid", fgColor="FFF2CC")  # kullanıcının dolduracağı sütunlar
    for column, (_, width) in enumerate(REVIEW_COLUMNS, start=1):
        sheet.column_dimensions[sheet.cell(1, column).column_letter].width = width
    for row in sheet.iter_rows(max_col=len(REVIEW_COLUMNS)):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            if cell.row == 1:
                cell.fill = header
                cell.font = Font(bold=True, color="FFFFFF")
            elif cell.column >= len(REVIEW_COLUMNS) - 1:
                cell.fill = to_fill
    approval = DataValidation(type="list", formula1=f'"{",".join(APPROVALS)}"', allow_blank=True)
    sheet.add_data_validation(approval)
    letter = sheet.cell(1, len(REVIEW_COLUMNS) - 1).column_letter
    approval.add(f"{letter}2:{letter}{len(references) + 1}")
    sheet.freeze_panes = "C2"
    target.parent.mkdir(parents=True, exist_ok=True)
    book.save(target)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Referans cevaplar (F13.4)")
    parser.add_argument("command", choices=("check", "review"))
    parser.add_argument("--group", help="personel, ogrenci… (verilmezse hepsi)")
    args = parser.parse_args(argv)
    references = load_references(args.group)
    if not references:
        raise SystemExit("Taslak bulunamadı.")
    if check(references):
        return 1
    if args.command == "review":
        target = EXCEL_DIR / f"referans_kontrol_{args.group or 'hepsi'}.xlsx"
        if target.exists():
            raise SystemExit(f"{target} zaten var; içindeki onaylar silinmesin diye durdu.")
        questions = {s.id: "\n".join(s.messages) for s in load_scenarios()}
        write_review(references, questions, target)
        print(f"Kontrol tablosu → {target}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    raise SystemExit(main())
