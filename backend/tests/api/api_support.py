"""API testlerinin sahte parçaları: embedder (Ollama yok) ve dil modeli (GPU yok).

conftest.py fikstürleri bunları kurar; testler sahtelerin ayarlarına (ör. models.ollama_up)
bu modülden ulaşır.
"""

import hashlib
import json
import threading
import time
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.errors import AppError, ModelUnavailableError
from app.llm.base import (
    DoneEvent,
    GenerationParams,
    LLMProvider,
    Prompt,
    StreamEvent,
    TokenEvent,
    Usage,
)
from app.llm.manager import ModelStatus, StatusCallback
from app.llm.registry import BY_ID, MODELS, ModelSpec
from app.services.container import Services


class FakeEmbedder:
    """Metnin özetinden 8 boyutlu sabit vektör (aynı metin = aynı vektör)."""

    name = "fake"

    @staticmethod
    def _vector(text: str) -> list[float]:
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        return [b / 255 for b in digest[:8]]

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return [self._vector(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vector(text)


class FakeProvider:
    """Cevabı token token akıtır. `delay` verilirse her token arasında bekler (iptal testleri)."""

    def __init__(self) -> None:
        self.tokens: list[str] = ["Risk, ", "zarar ", "olasılığıdır ", "[1]."]
        self.delay = 0.0
        self.fail: Exception | None = None
        self.prompts: list[Prompt] = []
        self.cancelled = threading.Event()

    @property
    def name(self) -> str:
        return "fake"

    def stream(
        self, prompt: Prompt, params: GenerationParams, cancel: threading.Event | None = None
    ) -> Iterator[StreamEvent]:
        self.prompts.append(prompt)
        if self.fail is not None:
            raise self.fail
        sent = 0
        for token in self.tokens:
            if cancel is not None and cancel.is_set():
                self.cancelled.set()
                yield DoneEvent(Usage(stop_reason="cancelled", completion_tokens=sent))
                return
            if self.delay:
                time.sleep(self.delay)
            sent += 1
            yield TokenEvent(token)
        yield DoneEvent(Usage(prompt_tokens=100, completion_tokens=sent, stop_reason="stop"))


@dataclass
class FakeModels:
    """ModelManager'ın sahtesi: durumlar ayarlanabilir, etkinleştirmeler kaydedilir."""

    provider: FakeProvider = field(default_factory=FakeProvider)
    ollama_up: bool = True
    bilge_installed: bool = True
    fail: AppError | None = None
    activated: list[str] = field(default_factory=list)
    touched: int = 0
    shut_down: bool = False

    def spec(self, model_id: str) -> ModelSpec:
        if model_id not in BY_ID:
            raise ModelUnavailableError(detail=f"Bilinmeyen model: {model_id}")
        return BY_ID[model_id]

    def ensure_ready(self, model_id: str, on_status: StatusCallback | None = None) -> LLMProvider:
        self.spec(model_id)
        if self.fail is not None:
            raise self.fail
        if model_id == "bilge-9b" and on_status is not None:
            on_status("BİLGE yükleniyor…")
        self.activated.append(model_id)
        return self.provider

    def statuses(self) -> list[ModelStatus]:
        result = []
        for spec in MODELS:
            if spec.provider == "ollama":
                state = "ready" if self.ollama_up else "offline"
                loaded = bool(self.activated) and self.activated[-1] == spec.id
            else:
                state = "ready" if self.bilge_installed else "missing"
                loaded = bool(self.activated) and self.activated[-1] == spec.id
            result.append(
                ModelStatus(spec.id, spec.label, spec.family, state, loaded, "", spec.note)  # type: ignore[arg-type]
            )
        return result

    def touch(self) -> None:
        self.touched += 1

    def warm_up(self, model_id: str, prompt: Prompt | None = None) -> bool:
        self.activated.append(model_id)
        return True

    def reranker_url(self) -> str | None:
        return None

    def shutdown_if_idle(self) -> bool:
        return False

    def shutdown(self) -> None:
        self.shut_down = True


@dataclass
class ApiEnv:
    client: TestClient
    app: FastAPI
    models: FakeModels
    services: Services


def parse_sse(text: str) -> list[tuple[str, dict[str, Any]]]:
    """SSE metnini (olay adı, veri) listesine çevirir; yorum satırları (keep-alive) atlanır."""
    events = []
    for block in text.replace("\r\n", "\n").split("\n\n"):
        name, data = "message", ""
        for line in block.split("\n"):
            if line.startswith("event: "):
                name = line[len("event: ") :]
            elif line.startswith("data: "):
                data += line[len("data: ") :]
        if data:
            events.append((name, json.loads(data)))
    return events


@dataclass
class Library:
    deneme: str
    isg: str


def add_library(services: Services, deneme_pdf: bytes, isg_pdf: bytes) -> Library:
    """Kütüphaneye iki test dokümanını doğrudan servisle ekler (yükleme ucu F4.3'te)."""
    deneme = services.ingestion.ingest(deneme_pdf, "deneme.pdf")
    isg = services.ingestion.ingest(isg_pdf, "isg_kanunu_6331.pdf")
    return Library(deneme.id, isg.id)
