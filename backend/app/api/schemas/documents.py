"""Doküman şemaları."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.rag.types import Page, StoredChunk
from app.storage.repositories.documents import DocumentInfo


class DocumentOut(BaseModel):
    id: str = Field(description="Parmak izi (SHA-256'nın ilk 16 karakteri)")
    filename: str
    size_bytes: int
    page_count: int
    chunk_count: int
    char_count: int
    status: str
    index_version: str
    stale: bool = Field(description="Eski ayarlarla indekslenmiş; reindex gerekir")
    created_at: datetime

    @classmethod
    def of(cls, info: DocumentInfo, current_index: str) -> "DocumentOut":
        return cls(
            id=info.id,
            filename=info.filename,
            size_bytes=info.size_bytes,
            page_count=info.page_count,
            chunk_count=info.chunk_count,
            char_count=info.char_count,
            status=info.status,
            index_version=info.index_version,
            stale=info.index_version != current_index,
            created_at=info.created_at,
        )


class PageOut(BaseModel):
    number: int = Field(description="1'den başlayan sayfa numarası")
    text: str

    @classmethod
    def of(cls, page: Page) -> "PageOut":
        return cls(number=page.number, text=page.text)


class ChunkOut(BaseModel):
    chunk_id: str
    document_id: str
    filename: str
    page: int
    chunk_index: int
    text: str
    char_count: int

    @classmethod
    def of(cls, chunk: StoredChunk) -> "ChunkOut":
        return cls(
            chunk_id=chunk.chunk_id,
            document_id=chunk.document_id,
            filename=chunk.filename,
            page=chunk.page,
            chunk_index=chunk.chunk_index,
            text=chunk.text,
            char_count=len(chunk.text),
        )
