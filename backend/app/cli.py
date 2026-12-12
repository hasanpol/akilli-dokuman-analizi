"""Komut satırı araçları (F2.6, F4.4).

Kullanım (proje kökünde):
  backend\\.venv\\Scripts\\python -m app.cli status      kütüphane ve indeks durumu
  backend\\.venv\\Scripts\\python -m app.cli reindex     eskimiş dokümanları yeniden indeksle
  backend\\.venv\\Scripts\\python -m app.cli migrate-v1  v1 sohbetlerini ve PDF'lerini taşı

Ne zaman reindex? Parçalama, embedding modeli, önekler ya da temizlik ayarı değişince eski
vektörler yeni sorgularla uyumsuz olur. v1'de kütüphaneyi elle silmek gerekiyordu; burada
PDF'ler saklandığı için yeniden işlenir. Arama yöntemi (dense/hibrit) indeksi etkilemez.
"""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from app.core.config import PROJECT_ROOT, get_settings
from app.core.errors import AppError
from app.core.logging import configure_logging
from app.services.ingestion import INDEX_VERSION_KEY, IngestionService, build_ingestion_service
from app.services.migration import migrate_v1
from app.storage.db import create_db_engine, init_db, make_session_factory
from app.storage.repositories.conversations import ConversationRepository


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


def cmd_migrate_v1(source: Path) -> int:
    """v1 verisini (Veri/) v2'ye taşır. Ollama açık olmalı (PDF'ler yeniden işlenir)."""
    if not source.is_dir():
        print(f"HATA: v1 klasörü bulunamadı: {source}", file=sys.stderr)
        return 1
    settings = get_settings()
    configure_logging(settings.logs_dir)
    settings.ensure_dirs()
    engine = create_db_engine(settings.db_path)
    try:
        init_db(engine)
        sessions = make_session_factory(engine)
        ingestion = build_ingestion_service(settings, sessions=sessions)
        print(f"v1 verisi taşınıyor: {source} -> {settings.data_dir}")
        result = migrate_v1(
            source, ingestion, ConversationRepository(sessions), settings.default_model, print
        )
    finally:
        engine.dispose()
    print(
        f"Dokümanlar: {len(result.documents_added)} eklendi, "
        f"{len(result.documents_skipped)} zaten vardı, {len(result.documents_failed)} hatalı. "
        f"Sohbetler: {result.conversations_added} taşındı ({result.messages_added} mesaj), "
        f"{result.conversations_skipped} zaten vardı."
    )
    if result.documents_failed:
        print("Sorunu giderip komutu yeniden çalıştır; taşınanlar atlanır.", file=sys.stderr)
        return 1
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.cli", description="Kütüphane araçları")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status", help="kütüphane ve indeks durumu")
    sub.add_parser("reindex", help="eskimiş dokümanları yeniden indeksle")
    migrate = sub.add_parser("migrate-v1", help="v1 sohbetlerini ve PDF'lerini taşı")
    migrate.add_argument(
        "--source",
        type=Path,
        default=PROJECT_ROOT / "data" / "v1-arsiv",
        help="v1 veri klasörü (F9.3'ten beri data/v1-arsiv; eskiden Veri/)",
    )
    args = parser.parse_args(argv)
    if args.command == "migrate-v1":
        return cmd_migrate_v1(args.source)
    return cmd_status() if args.command == "status" else cmd_reindex()


if __name__ == "__main__":
    sys.exit(main())
