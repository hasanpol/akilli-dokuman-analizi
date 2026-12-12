"""Sağlık kontrolü şeması."""

from typing import Literal

from pydantic import BaseModel, Field


class HealthOut(BaseModel):
    status: Literal["ok", "degraded"] = Field(
        description="ok: soru sorulabilir. degraded: veritabanı ya da Ollama erişilemiyor."
    )
    version: str
    database: bool
    ollama: bool
    llama_server: Literal["running", "stopped", "missing"] = Field(
        description="BİLGE sunucusu: çalışıyor, kapalı (seçilince açılır) ya da kurulu değil"
    )
    document_count: int
    index_current: bool = Field(description="Kütüphane şu anki ayarlarla mı indekslendi")
    stale_documents: int = Field(description="Eski ayarlarla indekslenmiş doküman sayısı")
