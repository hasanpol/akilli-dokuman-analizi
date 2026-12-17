"""Dil modeli arayüzü (F3.1).

Uygulama hangi modelin hangi sunucuda çalıştığını bilmez; yalnız `LLMProvider.stream()`
çağırır. İki istem biçimi var:
  - ChatPrompt: rol/metin mesaj listesi (Ministral gibi sohbet modelleri, Ollama).
  - CompletionPrompt: tek parça düz metin, model devamını yazar (BİLGE Base, llama.cpp).

`stream()` bir olay üreteci döner: önce `TokenEvent`'ler (cevabın parçaları), en sonda
tek bir `DoneEvent` (token sayıları, süreler, durma sebebi). Kullanıcı "durdur" derse:
`cancel` olayı işaretlenir ya da üreteç kapatılır (`close()`); sağlayıcı isteği keser ve
`DoneEvent(stop_reason="cancelled")` üretir.
"""

import threading
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from typing import Literal, Protocol

Role = Literal["system", "user", "assistant"]


@dataclass(frozen=True)
class Message:
    role: Role
    content: str


@dataclass(frozen=True)
class ChatPrompt:
    messages: tuple[Message, ...]


@dataclass(frozen=True)
class CompletionPrompt:
    text: str


Prompt = ChatPrompt | CompletionPrompt


@dataclass(frozen=True)
class GenerationParams:
    """Üretim ayarları. Ölçümlerde temperature 0 + sabit seed (F0.6: tekrar üretilebilirlik)."""

    temperature: float = 0.0
    max_tokens: int | None = None  # None: sağlayıcının varsayılanı
    stop: tuple[str, ...] = ()
    seed: int | None = None
    top_p: float | None = None
    repeat_penalty: float | None = None
    # GBNF dilbilgisi: çıktının biçimini zorlar (yalnız llama-server; Ollama yok sayar). F14.3
    grammar: str | None = None


@dataclass(frozen=True)
class Usage:
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    ttft_ms: float | None = None  # ilk token süresi (time to first token)
    total_ms: float | None = None
    stop_reason: str = ""  # "stop" (doğal/dizgi), "length" (sınır), "cancelled"


@dataclass(frozen=True)
class TokenEvent:
    text: str


@dataclass(frozen=True)
class DoneEvent:
    usage: Usage = field(default_factory=Usage)


StreamEvent = TokenEvent | DoneEvent


class LLMProvider(Protocol):
    @property
    def name(self) -> str:
        """Ör. "ollama:ministral-3:3b"; kayıtlara yazılır."""
        ...

    def stream(
        self,
        prompt: Prompt,
        params: GenerationParams,
        cancel: threading.Event | None = None,
    ) -> Iterator[StreamEvent]: ...


def collect(events: Iterator[StreamEvent]) -> tuple[str, Usage]:
    """Akışı sonuna kadar okur: (tam metin, kullanım). Ölçüm betikleri ve testler için."""
    parts: list[str] = []
    usage = Usage()
    for event in events:
        if isinstance(event, TokenEvent):
            parts.append(event.text)
        else:
            usage = event.usage
    return "".join(parts), usage


def messages(*pairs: tuple[Role, str]) -> ChatPrompt:
    """Kısa yazım: messages(("system", "..."), ("user", "..."))."""
    return ChatPrompt(tuple(Message(role, content) for role, content in pairs))


def as_dicts(items: Sequence[Message]) -> list[dict[str, str]]:
    return [{"role": m.role, "content": m.content} for m in items]
