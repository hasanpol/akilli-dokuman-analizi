"""Model şemaları (GET /api/models)."""

from typing import Literal

from pydantic import BaseModel, Field

from app.llm.manager import ModelStatus


class ModelStatusOut(BaseModel):
    id: str = Field(description="ministral-3b | ministral-8b | bilge-9b")
    label: str = Field(description="Arayüzde görünen ad")
    family: Literal["chat", "base"]
    state: Literal["ready", "loading", "offline", "missing"] = Field(
        description="ready: kullanılabilir · loading: yükleniyor · offline: sunucu kapalı · "
        "missing: bu bilgisayarda kurulu değil"
    )
    loaded: bool = Field(description="Şu an GPU belleğinde mi")
    detail: str = Field(description="Kullanıcıya açıklama, ör. 'ollama pull …'")
    note: str = Field(description="Ek not, ör. BİLGE lisans atfı")

    @classmethod
    def of(cls, status: ModelStatus) -> "ModelStatusOut":
        return cls(
            id=status.id,
            label=status.label,
            family=status.family,  # type: ignore[arg-type]
            state=status.state,
            loaded=status.loaded,
            detail=status.detail,
            note=status.note,
        )
