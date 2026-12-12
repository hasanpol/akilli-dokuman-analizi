"""Sohbet uçları: liste, oluştur, ayrıntı, güncelle, sil, .md dışa aktar, soru gönder (SSE)."""

import threading
from collections.abc import AsyncIterator, Iterator
from typing import Any
from urllib.parse import quote

from fastapi import APIRouter, Response
from pydantic import BaseModel

from app.api.deps import ServicesDep, require_documents
from app.api.schemas.common import ERROR_RESPONSES
from app.api.schemas.conversations import (
    ConversationCreate,
    ConversationDetailOut,
    ConversationOut,
    ConversationUpdate,
    MessageCreate,
    MessageOut,
    SourceOut,
)
from app.api.schemas.events import (
    DoneEventData,
    ErrorEventData,
    MetaEventData,
    StatusEventData,
    TokenEventData,
)
from app.api.sse import KEEPALIVE, EventStreamResponse, format_event, stream_from_thread
from app.core.errors import AppError
from app.services.chat import (
    ChatEvent,
    ChatRequest,
    DoneOut,
    ErrorOut,
    MetaEvent,
    StatusEvent,
    TokenOut,
)
from app.services.conversation_export import export_filename, to_markdown

router = APIRouter(prefix="/conversations", tags=["sohbetler"], responses=ERROR_RESPONSES)


@router.get("", response_model=list[ConversationOut])
def list_conversations(services: ServicesDep) -> list[ConversationOut]:
    """En son güncellenen en üstte (arayüz tarihe göre gruplar)."""
    return [ConversationOut.of(c) for c in services.conversations.all()]


@router.post("", response_model=ConversationOut, status_code=201)
def create_conversation(body: ConversationCreate, services: ServicesDep) -> ConversationOut:
    model_id = body.model_id or services.settings.default_model
    services.models.spec(model_id)
    require_documents(services, body.scope)
    return ConversationOut.of(services.conversations.create(body.scope, model_id))


@router.get("/{conversation_id}", response_model=ConversationDetailOut)
def get_conversation(conversation_id: str, services: ServicesDep) -> ConversationDetailOut:
    info = services.conversations.get(conversation_id)
    messages = [MessageOut.of(m) for m in services.conversations.messages(conversation_id)]
    return ConversationDetailOut(**ConversationOut.of(info).model_dump(), messages=messages)


@router.patch("/{conversation_id}", response_model=ConversationOut)
def update_conversation(
    conversation_id: str, body: ConversationUpdate, services: ServicesDep
) -> ConversationOut:
    """Yeniden adlandırma, kapsam ya da model değişikliği (yalnız verilen alanlar)."""
    if body.model_id is not None:
        services.models.spec(body.model_id)
    if body.scope is not None:
        require_documents(services, body.scope)
    info = services.conversations.update(
        conversation_id, title=body.title, scope=body.scope, model_id=body.model_id
    )
    return ConversationOut.of(info)


@router.delete("/{conversation_id}", status_code=204)
def delete_conversation(conversation_id: str, services: ServicesDep) -> Response:
    """Sohbet ve mesajları silinir; sorgu kayıtları (araştırma verisi) kalır."""
    services.conversations.delete(conversation_id)
    return Response(status_code=204)


@router.get(
    "/{conversation_id}/export",
    response_class=Response,
    responses={200: {"content": {"text/markdown": {}}, "description": "Sohbet (.md)"}},
)
def export_conversation(conversation_id: str, services: ServicesDep) -> Response:
    info = services.conversations.get(conversation_id)
    text = to_markdown(info, services.conversations.messages(conversation_id))
    filename = export_filename(info.title)
    return Response(
        text,
        media_type="text/markdown; charset=utf-8",
        headers={
            "Content-Disposition": (
                f"attachment; filename=\"sohbet.md\"; filename*=UTF-8''{quote(filename)}"
            )
        },
    )


# ---------------------------------------------------------------- soru gönder (SSE)
def chat_event_data(event: ChatEvent) -> BaseModel:
    """Servis olayını SSE veri şemasına çevirir."""
    match event:
        case StatusEvent():
            return StatusEventData(message=event.message)
        case MetaEvent():
            return MetaEventData(
                search_query=event.search_query,
                sources=[SourceOut.model_validate(s) for s in event.sources],
                model_id=event.model_id,
                prompt_version=event.prompt_version,
            )
        case TokenOut():
            return TokenEventData(text=event.text)
        case DoneOut():
            return DoneEventData(
                message_id=event.message_id,
                status=event.status,
                citations=event.citations,
                invalid_citations=event.invalid_citations,
                metrics=event.metrics,
            )
        case ErrorOut():
            return ErrorEventData(
                code=event.code, message=event.message, message_id=event.message_id
            )


_CHAT_STREAM_DOC: dict[int | str, dict[str, Any]] = {
    200: {
        "description": "Olay akışı: status → meta → token… → done (ya da error)",
        "content": {
            "text/event-stream": {
                "schema": {
                    "oneOf": [
                        {"$ref": f"#/components/schemas/{name}"}
                        for name in (
                            "StatusEventData",
                            "MetaEventData",
                            "TokenEventData",
                            "DoneEventData",
                            "ErrorEventData",
                        )
                    ]
                }
            }
        },
    }
}


@router.post(
    "/{conversation_id}/messages", response_class=EventStreamResponse, responses=_CHAT_STREAM_DOC
)
def send_message(
    conversation_id: str, body: MessageCreate, services: ServicesDep
) -> EventStreamResponse:
    """Soruyu gönderir, cevabı SSE akışı olarak döner (PLAN §4.6).

    Akış başlamadan denetlenenler (hata JSON olarak döner): sohbet var mı, model biliniyor mu,
    kapsamdaki dokümanlar var mı. Akış başladıktan sonraki hatalar `error` olayıyla gelir.
    İstemci bağlantıyı keserse üretim durur ve cevap `stopped` olarak kaydedilir.
    """
    services.conversations.get(conversation_id)
    if body.model_id is not None:
        services.models.spec(body.model_id)
    if body.scope is not None:
        require_documents(services, body.scope)
    request = ChatRequest(
        conversation_id=conversation_id,
        content=body.content,
        model_id=body.model_id,
        temperature=body.temperature,
        scope=body.scope,
        seed=body.seed,
    )

    def produce(cancel: threading.Event) -> Iterator[ChatEvent]:
        try:
            yield from services.chat.ask(request, cancel)
        except AppError as exc:  # akış başladıktan sonra: hata olayı
            yield ErrorOut(exc.code, exc.user_message)
        finally:
            services.models.touch()  # BİLGE'nin boşta kalma süresi buradan sayılır

    async def events() -> AsyncIterator[str]:
        async for event in stream_from_thread(produce):
            yield KEEPALIVE if event is None else format_event(chat_event_data(event))

    return EventStreamResponse(events())
