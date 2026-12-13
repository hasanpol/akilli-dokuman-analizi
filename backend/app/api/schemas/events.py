"""Akış (SSE) olaylarının veri şemaları.

Her olay iki satırdır:  `event: <tür>`  ve  `data: <JSON>`. JSON'daki `type` alanı olay
türüyle aynıdır (frontend tek bir birleşik tiple ayrıştırabilsin).

Sohbet:  status → meta → token… → done   (ya da error)
Yükleme: progress… → done                (ya da failed)
Analiz:  status… → token… → done          (ya da error)
"""

from typing import Any, Literal

from pydantic import BaseModel, Field

from app.api.schemas.conversations import SourceOut
from app.api.schemas.documents import AnalysisOut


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


class AnalysisStatusData(BaseModel):
    type: Literal["status"] = "status"
    message: str = Field(description="ör. 'Sayfa 1–12 okunuyor (1 / 9)'")
    ratio: float = Field(description="0–1 arası ilerleme")


class AnalysisDoneData(BaseModel):
    type: Literal["done"] = "done"
    analysis: AnalysisOut
    cached: bool = Field(description="saklı rapor döndü (model çalışmadı)")


ANALYSIS_EVENT_MODELS: tuple[type[BaseModel], ...] = (
    AnalysisStatusData,
    TokenEventData,
    AnalysisDoneData,
    ErrorEventData,
)
