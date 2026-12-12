"""Laboratuvar araması şemaları (POST /api/search)."""

from pydantic import BaseModel, Field

from app.api.schemas.conversations import SourceOut
from app.rag.types import ScoredChunk


class SearchIn(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    scope: list[str] | None = Field(default=None, description="Boş bırakılırsa bütün kütüphane")
    k: int | None = Field(default=None, ge=1, le=20, description="Modele gidecek parça sayısı")
    depth: int = Field(default=10, ge=1, le=30, description="Yöntem başına gösterilecek sıra")
    model_id: str | None = Field(default=None, description="İstem önizlemesinin modeli")


class SearchHitOut(BaseModel):
    rank: int
    chunk_id: str
    document_id: str
    filename: str
    page: int
    chunk_index: int
    score: float
    text: str

    @classmethod
    def of(cls, rank: int, hit: ScoredChunk) -> "SearchHitOut":
        c = hit.chunk
        return cls(
            rank=rank,
            chunk_id=c.chunk_id,
            document_id=c.document_id,
            filename=c.filename,
            page=c.page,
            chunk_index=c.chunk_index,
            score=round(hit.score, 4),
            text=c.text,
        )


class MethodResultOut(BaseModel):
    method: str = Field(description="dense | bm25 | hybrid (| mmr)")
    name: str
    active: bool = Field(description="Uygulamanın sohbette kullandığı yöntem mi")
    elapsed_ms: float
    hits: list[SearchHitOut]


class PromptMessageOut(BaseModel):
    role: str
    content: str


class SearchOut(BaseModel):
    query: str
    active_method: str
    k: int
    results: list[MethodResultOut]
    sources: list[SourceOut] = Field(description="Modele gidecek kaynaklar (bütçeye sığanlar)")
    prompt_version: str
    prompt_messages: list[PromptMessageOut] = Field(description="Sohbet modelleri için")
    prompt_text: str = Field(description="Base model (BİLGE) için düz istem metni")
    prompt_tokens_estimate: int
