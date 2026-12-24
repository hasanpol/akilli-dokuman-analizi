"""Tablo soruları ölçümü (F16.3): model planı + hesap, elle yazılmış SQL ile karşılaştırılır.

    backend\\.venv\\Scripts\\python.exe -m eval.runners.tables <dosya.xlsx> --sheet "<sayfa>"

Dosya geçici bir ADA_DATA_DIR'e yüklenir (gerçek kütüphaneye dokunmaz). Beklenen sonuç, aynı
sayfanın bu betikte ayrıca kurulan SQLite kopyasında çalıştırılan SQL'dir. SQL'i boş olan sorularda
beklenen, modelin "bu soru tabloyla hesaplanmaz" demesidir.
"""

import argparse
import csv
import os
import sqlite3
import tempfile
import time
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

DATASET = Path(__file__).resolve().parents[1] / "datasets" / "tablo_seti.csv"


def reference(path: Path, sheet: str) -> sqlite3.Connection:
    """Uygulamanın okuyucusundan bağımsız kopya: sütun adları aynen, tarihler ISO metni."""
    book = load_workbook(path, read_only=True, data_only=True)
    rows = book[sheet].iter_rows(values_only=True)
    header = [str(h) for h in next(rows)]
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE veri (" + ", ".join(f'"{h}"' for h in header) + ")")
    db.executemany(
        f"INSERT INTO veri VALUES ({', '.join('?' * len(header))})",
        ([v.isoformat(" ") if hasattr(v, "isoformat") else v for v in row] for row in rows),
    )
    book.close()
    return db


def expected_texts(db: sqlite3.Connection, sql: str) -> list[str]:
    from app.rag.tables.query import show

    def text(value: Any) -> str:
        return show(value.removesuffix(" 00:00:00") if isinstance(value, str) else value)

    return [text(v) for row in db.execute(sql) for v in row]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--sheet", required=True)
    parser.add_argument("--dataset", type=Path, default=DATASET)
    parser.add_argument("--library", type=Path, help="Dosyanın yüklü kaldığı geçici klasör.")
    parser.add_argument("--model", default="ministral-8b")
    args = parser.parse_args()
    if args.library is not None:
        os.environ["ADA_DATA_DIR"] = str(args.library.resolve())
        run(args)
        return
    with tempfile.TemporaryDirectory(prefix="ada_tablo_", ignore_cleanup_errors=True) as folder:
        os.environ["ADA_DATA_DIR"] = folder
        run(args)


def run(args: argparse.Namespace) -> None:
    from app.core.config import get_settings
    from app.llm.manager import ModelManager
    from app.services.ingestion import build_ingestion_service
    from app.services.tables import TableQuestions

    settings = get_settings()
    service = build_ingestion_service(settings)
    started = time.perf_counter()
    ready = service.list_documents()  # --library: önceki çalıştırmada yüklendi
    info = ready[0] if ready else service.ingest(args.file.read_bytes(), args.file.name)
    seconds = time.perf_counter() - started
    print(
        f"Yükleme {seconds:.1f} sn, {info.page_count} sayfa, {info.chunk_count} parça", flush=True
    )
    for note in info.notes:
        print("  not:", note)
    db = reference(args.file, args.sheet)
    questions = TableQuestions(service)
    manager = ModelManager(settings)
    good = total = 0
    try:
        provider = manager.ensure_ready(args.model)
        with args.dataset.open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle, delimiter=";"))
        for row in rows:
            question, sql = row["soru"], row["sql"]
            started = time.perf_counter()
            found = questions.candidates([info.id], question)
            result = questions.answer(provider, question, found)
            seconds = time.perf_counter() - started
            wanted = expected_texts(db, sql) if sql else []
            if not sql:
                ok = result is None
            else:
                ok = result is not None and all(w in result.text for w in wanted)
            good += ok
            total += 1
            print(f"{'DOĞRU ' if ok else 'YANLIŞ'} {seconds:4.1f} sn  {question}", flush=True)
            if not ok:
                print("   beklenen:", wanted or "tablo dışı")
                print("   plan    :", result.plan if result else None)
                print("   cevap   :", result.text.replace("\n", " / ") if result else None)
        print(f"Sonuç: {good} / {total}")
    finally:
        manager.shutdown()
        db.close()


if __name__ == "__main__":
    main()
