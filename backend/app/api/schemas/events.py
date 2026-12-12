"""Akış (SSE) olaylarının veri şemaları.

Her olay iki satırdır:  `event: <tür>`  ve  `data: <JSON>`. JSON'daki `type` alanı olay
türüyle aynıdır (frontend tek bir birleşik tiple ayrıştırabilsin).

Sohbet:  status → meta → token… → done   (ya da error)
Yükleme: progress… → done                (ya da failed)
"""

from typing import Any, Literal

from pydantic import BaseModel, Field

from app.api.schemas.conversations import SourceOut


class StatusEventData(BaseModel):
    type: Literal["status"] = "status"
    message: str = Field(description="ör. 'BİLGE yükleniyor…'")


class MetaEventData(BaseModel):
    type: Literal["meta"] = "meta"
    search_query: str
    sources: list[SourceOut]
    model_id: str
    prompt_version: str


class TokenEventData(BaseModel):
    type: Literal["token"] = "token"
    text: str


class DoneEventData(BaseModel):
    type: Literal["done"] = "done"
    message_id: int
    status: str = Field(description="answered | not_found | stopped")
    citations: list[int]
    invalid_citations: list[int]
    metrics: dict[str, Any]


class ErrorEventData(BaseModel):
    type: Literal["error"] = "error"
    code: str
    message: str
    message_id: int | None = None


CHAT_EVENT_MODELS: tuple[type[BaseModel], ...] = (
    StatusEventData,
    MetaEventData,
    TokenEventData,
    DoneEventData,
    ErrorEventData,
)
