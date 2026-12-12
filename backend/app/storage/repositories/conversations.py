"""Sohbet ve mesaj deposu (F3.6). API'nin sohbet uçları (F4) da bunu kullanır."""

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.errors import ConversationNotFoundError
from app.storage.models import Conversation, Message, QueryLog, utc_now

DEFAULT_TITLE = "Yeni sohbet"
TITLE_LENGTH = 60
# Geçmiş penceresine giren cevap durumları: yarım (stopped) ve hatalı cevaplar modele geri
# verilmez; model yarım cümleyi "kendi söylediği" sanıp üstüne kurmasın.
HISTORY_STATUSES = ("answered", "not_found")


@dataclass(frozen=True)
class ConversationInfo:
    id: str
    title: str
    scope: list[str]
    model_id: str
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class MessageInfo:
    id: int
    conversation_id: str
    role: str
    content: str
    status: str
    model_id: str
    prompt_version: str
    search_query: str
    sources: list[dict[str, Any]]
    metrics: dict[str, Any]
    created_at: datetime


def _conversation(row: Conversation) -> ConversationInfo:
    return ConversationInfo(
        row.id, row.title, list(row.scope), row.model_id, row.created_at, row.updated_at
    )


def _message(row: Message) -> MessageInfo:
    return MessageInfo(
        id=row.id,
        conversation_id=row.conversation_id,
        role=row.role,
        content=row.content,
        status=row.status,
        model_id=row.model_id,
        prompt_version=row.prompt_version,
        search_query=row.search_query,
        sources=list(row.sources),
        metrics=dict(row.metrics),
        created_at=row.created_at,
    )


def make_title(question: str) -> str:
    """İlk sorudan kısa başlık: tek satır, en fazla 60 karakter, kelime ortasında kesmez."""
    text = " ".join(question.split())
    if len(text) <= TITLE_LENGTH:
        return text or DEFAULT_TITLE
    cut = text[:TITLE_LENGTH].rsplit(" ", 1)[0]
    return cut + "…"


class ConversationRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._sessions = session_factory

    # ------------------------------------------------------------ sohbetler
    def create(
        self, scope: list[str] | None = None, model_id: str = "", title: str = DEFAULT_TITLE
    ) -> ConversationInfo:
        row = Conversation(
            id=uuid.uuid4().hex, title=title, scope=list(scope or []), model_id=model_id
        )
        with self._sessions() as session, session.begin():
            session.add(row)
        return _conversation(row)

    def get(self, conversation_id: str) -> ConversationInfo:
        with self._sessions() as session:
            row = session.get(Conversation, conversation_id)
            if row is None:
                raise ConversationNotFoundError(detail=conversation_id)
            return _conversation(row)

    def all(self) -> list[ConversationInfo]:
        """En son güncellenen en üstte."""
        with self._sessions() as session:
            rows = session.scalars(select(Conversation).order_by(Conversation.updated_at.desc()))
            return [_conversation(row) for row in rows]

    def update(
        self,
        conversation_id: str,
        *,
        title: str | None = None,
        scope: list[str] | None = None,
        model_id: str | None = None,
    ) -> ConversationInfo:
        with self._sessions() as session, session.begin():
            row = session.get(Conversation, conversation_id)
            if row is None:
                raise ConversationNotFoundError(detail=conversation_id)
            if title is not None:
                row.title = title
            if scope is not None:
                row.scope = list(scope)
            if model_id is not None:
                row.model_id = model_id
            row.updated_at = utc_now()
            return _conversation(row)

    def exists(self, conversation_id: str) -> bool:
        with self._sessions() as session:
            return session.get(Conversation, conversation_id) is not None

    def import_conversation(
        self,
        conversation: ConversationInfo,
        messages: list[dict[str, Any]],
    ) -> None:
        """Dışarıdan gelen sohbeti (v1 göçü, F4.4) zamanlarıyla birlikte tek işlemde yazar.

        `messages`: Message alanları (role, content, status, sources, created_at…).
        """
        with self._sessions() as session, session.begin():
            session.add(
                Conversation(
                    id=conversation.id,
                    title=conversation.title,
                    scope=list(conversation.scope),
                    model_id=conversation.model_id,
                    created_at=conversation.created_at,
                    updated_at=conversation.updated_at,
                )
            )
            session.flush()
            for fields in messages:
                session.add(Message(conversation_id=conversation.id, **fields))

    def remove_document_from_scopes(self, document_id: str) -> int:
        """Silinen dokümanı bütün sohbetlerin kapsamından çıkarır; etkilenen sohbet sayısı."""
        changed = 0
        with self._sessions() as session, session.begin():
            for row in session.scalars(select(Conversation)):
                if document_id in row.scope:
                    row.scope = [d for d in row.scope if d != document_id]
                    changed += 1
        return changed

    def delete(self, conversation_id: str) -> None:
        with self._sessions() as session, session.begin():
            row = session.get(Conversation, conversation_id)
            if row is None:
                raise ConversationNotFoundError(detail=conversation_id)
            # Mesajlar veritabanında CASCADE ile silinir; sorgu kayıtları (araştırma verisi)
            # kalır, message_id'leri boşalır (SET NULL).
            session.delete(row)

    # ------------------------------------------------------------ mesajlar
    def add_message(self, conversation_id: str, role: str, content: str, **fields: Any) -> int:
        """Mesajı kaydeder, sohbetin güncellenme zamanını ilerletir; ilk soruda başlık koyar."""
        with self._sessions() as session, session.begin():
            conversation = session.get(Conversation, conversation_id)
            if conversation is None:
                raise ConversationNotFoundError(detail=conversation_id)
            row = Message(conversation_id=conversation_id, role=role, content=content, **fields)
            session.add(row)
            conversation.updated_at = utc_now()
            if role == "user" and conversation.title == DEFAULT_TITLE:
                conversation.title = make_title(content)
            session.flush()
            return row.id

    def messages(self, conversation_id: str) -> list[MessageInfo]:
        with self._sessions() as session:
            rows = session.scalars(
                select(Message)
                .where(Message.conversation_id == conversation_id)
                .order_by(Message.id)
            )
            return [_message(row) for row in rows]

    def history(self, conversation_id: str, turns: int) -> list[tuple[str, str]]:
        """Son `turns` soru-cevap çifti, eskiden yeniye (v1 geçmiş penceresi)."""
        pairs: list[tuple[str, str]] = []
        question: str | None = None
        for message in self.messages(conversation_id):
            if message.role == "user":
                question = message.content
            elif question is not None:
                if message.status in HISTORY_STATUSES:
                    pairs.append((question, message.content))
                question = None
        return pairs[-turns:] if turns > 0 else []

    def user_questions(self, conversation_id: str) -> list[str]:
        """Sohbetteki bütün kullanıcı soruları, eskiden yeniye (devam sorusu birleştirme için)."""
        return [m.content for m in self.messages(conversation_id) if m.role == "user"]

    # ------------------------------------------------------------ sorgu kaydı
    def add_query_log(
        self,
        message_id: int,
        context: str,
        prompt: str,
        settings: dict[str, Any],
        metrics: dict[str, Any],
    ) -> None:
        with self._sessions() as session, session.begin():
            session.add(
                QueryLog(
                    message_id=message_id,
                    context=context,
                    prompt=prompt,
                    settings=settings,
                    metrics=metrics,
                )
            )

    def query_log_rows(self) -> list[dict[str, Any]]:
        """Sorgu kayıtları + bağlı cevap mesajı (durum, metin, sohbet), eskiden yeniye (F4.5).

        Sohbet silinmişse mesaj alanları boş gelir; kayıt (araştırma verisi) yine dışa aktarılır.
        """
        query = (
            select(QueryLog, Message)
            .outerjoin(Message, QueryLog.message_id == Message.id)
            .order_by(QueryLog.id)
        )
        with self._sessions() as session:
            return [
                {
                    "id": log.id,
                    "created_at": log.created_at,
                    "message_id": log.message_id,
                    "conversation_id": message.conversation_id if message else "",
                    "status": message.status if message else "",
                    "answer": message.content if message else "",
                    "sources": list(message.sources) if message else [],
                    "context": log.context,
                    "settings": dict(log.settings),
                    "metrics": dict(log.metrics),
                }
                for log, message in session.execute(query).all()
            ]

    def query_logs(self) -> list[dict[str, Any]]:
        with self._sessions() as session:
            rows = session.scalars(select(QueryLog).order_by(QueryLog.id))
            return [
                {
                    "message_id": r.message_id,
                    "context": r.context,
                    "prompt": r.prompt,
                    "settings": dict(r.settings),
                    "metrics": dict(r.metrics),
                    "created_at": r.created_at,
                }
                for r in rows
            ]
