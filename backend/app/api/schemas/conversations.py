"""Sohbet ve mesaj şemaları."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

from app.storage.repositories.conversations import ConversationInfo, MessageInfo


class SourceOut(BaseModel):
    """Cevaba bağlam olarak giden bir kaynak (parça). `n` = cevaptaki atıf numarası [n]."""

    n: int
    document_id: str
    filename: str
    page: int
    chunk_id: str
    score: float | None = Field(description="Arama skoru (v1'den taşınan mesajlarda yok)")
    text: str


class ConversationOut(BaseModel):
    id: str
    title: str
    scope: list[str] = Field(description="Aramaya katılan doküman kimlikleri; boşsa genel sohbet")
    model_id: str
    created_at: datetime
    updated_at: datetime

    @classmethod
    def of(cls, info: ConversationInfo) -> "ConversationOut":
        return cls(
            id=info.id,
            title=info.title,
            scope=info.scope,
            model_id=info.model_id,
            created_at=info.created_at,
            updated_at=info.updated_at,
        )


class MessageOut(BaseModel):
    id: int
    role: str = Field(description="user | assistant")
    content: str
    status: str = Field(description="answered | not_found | stopped | error (soruda boş)")
    model_id: str
    prompt_version: str
    search_query: str
    sources: list[SourceOut]
    metrics: dict[str, Any]
    created_at: datetime

    @classmethod
    def of(cls, info: MessageInfo) -> "MessageOut":
        return cls(
            id=info.id,
            role=info.role,
            content=info.content,
            status=info.status,
            model_id=info.model_id,
            prompt_version=info.prompt_version,
            search_query=info.search_query,
            sources=[SourceOut.model_validate(s) for s in info.sources],
            metrics=info.metrics,
            created_at=info.created_at,
        )


class ConversationDetailOut(ConversationOut):
    messages: list[MessageOut]


class ConversationCreate(BaseModel):
    scope: list[str] = Field(default_factory=list)
    model_id: str | None = None


class ConversationUpdate(BaseModel):
    """Yalnız verilen alanlar değişir."""

    title: str | None = Field(default=None, max_length=255)
    scope: list[str] | None = None
    model_id: str | None = None

    @field_validator("title")
    @classmethod
    def _title_not_blank(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("başlık boş olamaz")
        return value.strip() if value is not None else None


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=4000, description="Kullanıcının sorusu")
    model_id: str | None = Field(default=None, description="Verilmezse sohbetin modeli")
    mode: Literal["strict", "analysis"] = Field(
        default="strict",
        description=(
            "strict: yalnız kaynaktaki bilgi (ölçülmüş varsayılan) · analysis: kaynaklı cevap "
            "ve ardından ayrı bir 'Değerlendirme' (yorum) bölümü (F10.5)"
        ),
    )
    temperature: float | None = Field(default=None, ge=0.0, le=2.0)
    scope: list[str] | None = Field(
        default=None, description="Verilirse sohbetin kapsamı bununla güncellenir"
    )
    seed: int | None = None

    @field_validator("content")
    @classmethod
    def _content_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("soru boş olamaz")
        return value.strip()
