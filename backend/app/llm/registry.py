"""Model kayıt defteri (PLAN §4.4): arayüzdeki 3 model. Embedding modeli burada değil."""

from dataclasses import dataclass
from typing import Literal

ProviderKind = Literal["ollama", "llamacpp"]
PromptFamily = Literal["chat", "base"]


@dataclass(frozen=True)
class ModelSpec:
    id: str
    label: str  # arayüzde görünen ad
    provider: ProviderKind
    family: PromptFamily  # chat: mesaj listesi; base: few-shot düz metin (completion)
    source: str  # Ollama model adı ya da "bilge" (yollar .env'de)
    note: str = ""


MODELS: tuple[ModelSpec, ...] = (
    ModelSpec("ministral-3b", "Ministral 3B · hızlı", "ollama", "chat", "ministral-3:3b"),
    ModelSpec("ministral-8b", "Ministral 8B · daha doğru", "ollama", "chat", "ministral-3:8b"),
    ModelSpec(
        "bilge-9b",
        "BİLGE 9B · TÜBİTAK (deneysel)",
        "llamacpp",
        "base",
        "bilge",
        note="Bilge ile geliştirilmiştir · https://bilge.gov.tr/license",
    ),
)

BY_ID = {spec.id: spec for spec in MODELS}
