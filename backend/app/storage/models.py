"""Veritabanı tabloları (F1.4). Şema: PLAN §4.5.

Sohbet ve kayıt tabloları burada tanımlı ama F4'te kullanılmaya başlanır; şemanın baştan
tek seferde kurulması sonradan göç (migration) ihtiyacını azaltır.
"""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Dialect, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import TypeDecorator

from app.storage.db import Base


def utc_now() -> datetime:
    return datetime.now(UTC)


class UtcDateTime(TypeDecorator[datetime]):
    """Zamanı UTC olarak saklar ve saat dilimiyle (UTC) geri verir (F4.4'te bulundu).

    SQLite saat dilimi tutmaz: SQLAlchemy'nin UtcDateTime() değeri saat dilimsiz
    (naive) geri veriyordu. API bunu "Z"siz yazınca tarayıcı yerel saat sanıp 3 saat
    kaydırırdı. Yazarken UTC'ye çevrilir, okurken UTC etiketi geri takılır.
    """

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is not None and value.tzinfo is not None:
            value = value.astimezone(UTC).replace(tzinfo=None)
        return value

    def process_result_value(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is not None and value.tzinfo is None:
            value = value.replace(tzinfo=UTC)
        return value


class Document(Base):
    """Kütüphanedeki bir doküman. Kimlik = parmak izi (SHA-256'nın ilk 16 karakteri)."""

    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(String(16), primary_key=True)
    filename: Mapped[str] = mapped_column(String(255))
    size_bytes: Mapped[int] = mapped_column(Integer)
    # F10.3 (şema 2): biçim, orijinal uzantı, OCR'lanan sayfa sayısı, kullanıcıya notlar.
    # pdf | image | docx | pptx | xlsx | csv | text | markdown | html
    kind: Mapped[str] = mapped_column(String(16), default="pdf", server_default="pdf")
    extension: Mapped[str] = mapped_column(String(16), default=".pdf", server_default=".pdf")
    ocr_pages: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    notes: Mapped[list[str]] = mapped_column(JSON, default=list, server_default="[]")
    page_count: Mapped[int] = mapped_column(Integer, default=0)
    chunk_count: Mapped[int] = mapped_column(Integer, default=0)
    char_count: Mapped[int] = mapped_column(Integer, default=0)
    # processing | ready | failed
    status: Mapped[str] = mapped_column(String(16), default="processing")
    index_version: Mapped[str] = mapped_column(String(32), default="")
    created_at: Mapped[datetime] = mapped_column(UtcDateTime(), default=utc_now)


class IngestionJob(Base):
    """Bir dokümanın işlenme işi (yükleme ilerlemesi için)."""

    __tablename__ = "ingestion_jobs"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    document_id: Mapped[str | None] = mapped_column(String(16), nullable=True)
    filename: Mapped[str] = mapped_column(String(255))
    # queued | running | done | failed
    status: Mapped[str] = mapped_column(String(16), default="queued")
    progress: Mapped[float] = mapped_column(Float, default=0.0)
    message: Mapped[str] = mapped_column(Text, default="")
    error_code: Mapped[str] = mapped_column(String(32), default="")  # F4.3: başarısızsa
    created_at: Mapped[datetime] = mapped_column(UtcDateTime(), default=utc_now)
    finished_at: Mapped[datetime | None] = mapped_column(UtcDateTime(), nullable=True)


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    title: Mapped[str] = mapped_column(String(255), default="Yeni sohbet")
    # Bu sohbette aramaya katılan doküman kimlikleri (her sohbet kendi kapsamını hatırlar)
    scope: Mapped[list[str]] = mapped_column(JSON, default=list)
    model_id: Mapped[str] = mapped_column(String(64), default="")
    created_at: Mapped[datetime] = mapped_column(UtcDateTime(), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(UtcDateTime(), default=utc_now)


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    conversation_id: Mapped[str] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"), index=True
    )
    role: Mapped[str] = mapped_column(String(16))  # user | assistant
    content: Mapped[str] = mapped_column(Text)
    # answered | not_found | stopped | error (kullanıcı mesajında boş)
    status: Mapped[str] = mapped_column(String(16), default="")
    model_id: Mapped[str] = mapped_column(String(64), default="")
    prompt_version: Mapped[str] = mapped_column(String(64), default="")
    search_query: Mapped[str] = mapped_column(Text, default="")
    sources: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    metrics: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime(), default=utc_now)


class QueryLog(Base):
    """Her sorunun ayrıntılı kaydı (v1'deki kayit.csv'nin yerine; CSV'ye aktarılabilir)."""

    __tablename__ = "query_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    message_id: Mapped[int | None] = mapped_column(
        ForeignKey("messages.id", ondelete="SET NULL"), nullable=True
    )
    context: Mapped[str] = mapped_column(Text, default="")
    prompt: Mapped[str] = mapped_column(Text, default="")
    settings: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    metrics: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime(), default=utc_now)


class Meta(Base):
    """Anahtar-değer ayarları: schema_version, index_version."""

    __tablename__ = "meta"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(Text)


class DocumentAnalysis(Base):
    """Bir dokümanın analiz raporu (F10.6): özet, ana konular, önemli bilgiler, değerlendirme.

    Uzun dokümanın analizi dakikalar sürebildiği için sonuç saklanır (önbellek). Doküman ve
    model başına bir satır; "yeniden oluştur" satırı günceller. Doküman silinince silinir.
    """

    __tablename__ = "document_analyses"

    document_id: Mapped[str] = mapped_column(
        String(16), ForeignKey("documents.id", ondelete="CASCADE"), primary_key=True
    )
    model_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    content: Mapped[str] = mapped_column(Text)
    prompt_version: Mapped[str] = mapped_column(String(64), default="")
    # süre, bölüm sayısı, sayfa sayısı, token sayıları
    metrics: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime(), default=utc_now)
