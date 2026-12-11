"""Komut satırı araçları (F2.6).

Kullanım (proje kökünde):
  backend\\.venv\\Scripts\\python -m app.cli status    kütüphane ve indeks durumu
  backend\\.venv\\Scripts\\python -m app.cli reindex   eskimiş dokümanları yeniden indeksle

Ne zaman reindex? Parçalama, embedding modeli, önekler ya da temizlik ayarı değişince eski
vektörler yeni sorgularla uyumsuz olur. v1'de kütüphaneyi elle silmek gerekiyordu; burada
PDF'ler saklandığı için yeniden işlenir. Arama yöntemi (dense/hibrit) indeksi etkilemez.
"""

import argparse
import sys
from collections.abc import Sequence

from app.core.config import get_settings
from app.core.errors import AppError
from app.core.logging import configure_logging
from app.services.ingestion import INDEX_VERSION_KEY, IngestionService, build_ingestion_service


def _service() -> IngestionService:
    settings = get_settings()
    configure_logging(settings.logs_dir)
    return build_ingestion_service(settings)


def cmd_status() -> int:
    service = _service()
    documents = service.list_documents()
    stale = {d.id for d in service.stale_documents()}
    print(f"Kütüphane: {len(documents)} doküman, {service.vectors.count()} parça")
    print(
        f"İndeks sürümü: şu anki ayarlar {service.index_version}, "
        f"kayıtlı {service.meta.get(INDEX_VERSION_KEY) or '-'}"
    )
    for doc in documents:
        mark = "ESKİ" if doc.id in stale else "ok"
        print(f"  [{mark:>4}] {doc.filename}: {doc.page_count} sayfa, {doc.chunk_count} parça")
    if stale:
        print(
            f"{len(stale)} doküman eski ayarlarla indekslenmiş. Çalıştır: python -m app.cli reindex"
        )
        return 2
    print("İndeks güncel.")
    return 0


def cmd_reindex() -> int:
    service = _service()
    stale = service.stale_documents()
    if not stale:
        print("İndeks zaten güncel; yapılacak iş yok.")
        return 0
    print(f"{len(stale)} doküman yeniden indekslenecek (yeni sürüm {service.index_version}).")
    try:
        done = service.reindex(lambda _ratio, message: print(f"  {message}"))
    except AppError as exc:
        print(f"HATA: {exc.user_message}", file=sys.stderr)
        print("Sorunu giderip komutu yeniden çalıştır; kaldığı yerden devam eder.", file=sys.stderr)
        return 1
    total = sum(d.chunk_count for d in done)
    print(f"Tamamlandı: {len(done)} doküman, {total} parça.")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.cli", description="Kütüphane araçları")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status", help="kütüphane ve indeks durumu")
    sub.add_parser("reindex", help="eskimiş dokümanları yeniden indeksle")
    args = parser.parse_args(argv)
    return cmd_status() if args.command == "status" else cmd_reindex()


if __name__ == "__main__":
    sys.exit(main())
