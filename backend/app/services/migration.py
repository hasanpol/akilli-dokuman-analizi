"""v1 verisini v2'ye taşıma (F4.4): python -m app.cli migrate-v1

v1 (Streamlit) verisi `Veri/` klasöründeydi; F9.3'te `data/v1-arsiv/`'e taşındı (git dışı):
  Veri/dokumanlar/<parmak_izi>.pdf   yüklenen PDF'lerin kopyaları (adları yok)
  Veri/vektor_db/chroma.sqlite3      v1 kütüphanesi; parçaların etiketinde "dosya" adı var
  Veri/sohbetler/<kimlik>.json       sohbetler (başlık, mesajlar, kullanılan parçalar)

Yapılanlar:
  1. Dosya adları v1 Chroma veritabanından SALT OKUNUR okunur (dosyaya yazılmaz; v1 Chroma
     sürümüyle uyum sorunu olmasın diye chromadb ile değil, düz SQLite ile).
  2. Her PDF v2'de baştan işlenir (v2 parçalayıcısı + embedding; vektörler taşınmaz).
  3. Sohbetler SQLite'a yazılır. Cevap durumu v2'nin "yok" tespitiyle belirlenir, kaynaklar
     dosya adından v2 doküman kimliğine bağlanır, sohbet kapsamı bu dokümanlar olur.
Komut tekrar çalıştırılabilir: kütüphanede olan doküman ve taşınmış sohbet atlanır.
Kaynak klasöre hiçbir şey yazılmaz.
"""

import json
import logging
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.core.errors import AppError
from app.rag.generation import postprocess
from app.rag.ingestion import fingerprint
from app.services.ingestion import IngestionService
from app.storage.repositories.conversations import (
    ConversationInfo,
    ConversationRepository,
    make_title,
)

logger = logging.getLogger(__name__)

V1_PROMPT_VERSION = "v1"  # v1'in istemi (rag_chat@v1'in kaynağı); sürüm adı v1'de yoktu
Report = Callable[[str], None]


@dataclass
class MigrationReport:
    documents_added: list[str] = field(default_factory=list)
    documents_skipped: list[str] = field(default_factory=list)
    documents_failed: list[tuple[str, str]] = field(default_factory=list)
    conversations_added: int = 0
    conversations_skipped: int = 0
    messages_added: int = 0


def read_v1_filenames(chroma_db: Path) -> dict[str, str]:
    """v1 kütüphanesinden {parmak izi: dosya adı}. Veritabanı yoksa boş sözlük."""
    if not chroma_db.is_file():
        return {}
    uri = chroma_db.resolve().as_uri() + "?mode=ro"  # salt okunur
    connection = sqlite3.connect(uri, uri=True)
    try:
        rows = connection.execute(
            """
            SELECT fp.string_value, name.string_value
            FROM embedding_metadata AS fp
            JOIN embedding_metadata AS name ON name.id = fp.id AND name.key = 'dosya'
            WHERE fp.key = 'parmak_izi'
            GROUP BY fp.string_value
            """
        ).fetchall()
    finally:
        connection.close()
    return {str(fp): str(name) for fp, name in rows}


def _created_at(stamp: str, fallback: datetime) -> datetime:
    """v1 sohbet kimliği oluşturulma zamanıdır: '20261211_221610' (yerel saat)."""
    try:
        return datetime.strptime(stamp, "%Y%m%d_%H%M%S").astimezone().astimezone(UTC)
    except ValueError:
        return fallback


def convert_conversation(
    raw: dict[str, Any],
    name_to_id: dict[str, str],
    model_id: str,
    modified: datetime,
) -> tuple[ConversationInfo, list[dict[str, Any]]]:
    """v1 sohbet JSON'unu v2 sohbet + mesaj alanlarına çevirir."""
    stamp = str(raw.get("kimlik", ""))
    created = _created_at(stamp, modified)
    scope: list[str] = []
    messages: list[dict[str, Any]] = []
    for item in raw.get("mesajlar", []):
        role = item.get("role")
        content = str(item.get("content", ""))
        if role == "user":
            messages.append({"role": "user", "content": content, "created_at": created})
            continue
        if role != "assistant":
            continue
        sources = []
        for n, part in enumerate(item.get("parcalar") or [], start=1):
            filename = str(part.get("dosya", ""))
            document_id = name_to_id.get(filename, "")
            if document_id and document_id not in scope:
                scope.append(document_id)
            sources.append(
                {
                    "n": n,
                    "document_id": document_id,
                    "filename": filename,
                    "page": int(part.get("sayfa", 0)),
                    "chunk_id": "",
                    "score": None,
                    "text": str(part.get("metin", "")),
                }
            )
        result = postprocess(content, len(sources))
        messages.append(
            {
                "role": "assistant",
                "content": result.text,
                "status": result.status,
                "prompt_version": V1_PROMPT_VERSION,
                "search_query": str(item.get("arama_sorusu") or ""),
                "sources": sources,
                "metrics": {"migrated_from": "v1"},
                "created_at": created,
            }
        )
    info = ConversationInfo(
        id=f"v1_{stamp}" if stamp else f"v1_{created:%Y%m%d_%H%M%S}",
        title=make_title(str(raw.get("baslik") or "")),
        scope=scope,
        model_id=model_id,
        created_at=created,
        updated_at=max(created, modified),
    )
    return info, messages


def migrate_v1(
    source: Path,
    ingestion: IngestionService,
    conversations: ConversationRepository,
    model_id: str,
    report: Report = lambda _line: None,
) -> MigrationReport:
    result = MigrationReport()
    filenames = read_v1_filenames(source / "vektor_db" / "chroma.sqlite3")
    if not filenames:
        report("Uyarı: v1 kütüphanesinde dosya adı bulunamadı; PDF'ler parmak izi adıyla eklenir.")

    # 1) Dokümanlar
    for path in sorted((source / "dokumanlar").glob("*.pdf")):
        data = path.read_bytes()
        document_id = fingerprint(data)
        name = filenames.get(document_id, path.name)
        existing = ingestion.documents.get(document_id)
        if existing is not None and existing.status == "ready":
            result.documents_skipped.append(name)
            report(f"  atlandı (zaten var): {name}")
            continue
        try:
            info = ingestion.ingest(data, name)
        except AppError as exc:
            result.documents_failed.append((name, exc.user_message))
            report(f"  HATA: {name}: {exc.user_message}")
            continue
        result.documents_added.append(name)
        report(f"  eklendi: {name} ({info.page_count} sayfa, {info.chunk_count} parça)")

    # 2) Sohbetler
    name_to_id = {d.filename: d.id for d in ingestion.list_documents()}
    for path in sorted((source / "sohbetler").glob("*.json")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        modified = datetime.fromtimestamp(path.stat().st_mtime, tz=UTC)
        conversation, messages = convert_conversation(raw, name_to_id, model_id, modified)
        if conversations.exists(conversation.id):
            result.conversations_skipped += 1
            report(f"  atlandı (zaten taşınmış): {conversation.title}")
            continue
        conversations.import_conversation(conversation, messages)
        result.conversations_added += 1
        result.messages_added += len(messages)
        report(f"  taşındı: {conversation.title} ({len(messages)} mesaj)")
    return result
