"""OllamaProvider: sahte istemciyle birim testleri + gerçek Ollama ile @ollama testi."""

import threading
from collections.abc import Iterator
from typing import Any

import pytest

from app.core.config import Settings
from app.core.errors import ModelMissingError, OllamaUnavailableError
from app.llm.base import (
    CompletionPrompt,
    DoneEvent,
    GenerationParams,
    TokenEvent,
    collect,
    messages,
)
from app.llm.ollama_provider import OllamaProvider, list_ollama_models, model_installed


class FakeClient:
    def __init__(self, pieces: list[str], error: Exception | None = None) -> None:
        self.pieces = pieces
        self.error = error
        self.calls: list[dict[str, Any]] = []
        self.closed = False

    def _stream(self, key: str) -> Iterator[dict[str, Any]]:
        try:
            for piece in self.pieces:
                yield {key: {"content": piece}} if key == "message" else {key: piece}
            yield {
                key: {"content": ""} if key == "message" else "",
                "done_reason": "stop",
                "prompt_eval_count": 42,
                "eval_count": len(self.pieces),
            }
        finally:
            self.closed = True

    def chat(self, **kwargs: Any) -> Iterator[dict[str, Any]]:
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return self._stream("message")

    def generate(self, **kwargs: Any) -> Iterator[dict[str, Any]]:
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return self._stream("response")

    def ps(self) -> dict[str, Any]:
        return {"models": [{"model": "ministral-3:3b"}]}

    def list(self) -> dict[str, Any]:
        return {"models": [{"model": "ministral-3:3b"}, {"model": "embeddinggemma:latest"}]}


class Status404Error(Exception):
    status_code = 404


def provider(client: FakeClient) -> OllamaProvider:
    return OllamaProvider("ministral-3:3b", "http://x", client=client)


def test_akis_ve_kullanim() -> None:
    client = FakeClient(["Mer", "haba", "."])
    text, usage = collect(
        provider(client).stream(messages(("user", "selam")), GenerationParams(max_tokens=9))
    )
    assert text == "Merhaba."
    assert usage.prompt_tokens == 42
    assert usage.completion_tokens == 3
    assert usage.stop_reason == "stop"
    assert usage.ttft_ms is not None and usage.total_ms is not None
    options = client.calls[0]["options"]
    assert options == {"temperature": 0.0, "num_ctx": 4096, "num_predict": 9}
    assert client.calls[0]["messages"] == [{"role": "user", "content": "selam"}]


def test_completion_ham_istem() -> None:
    client = FakeClient(["devam"])
    params = GenerationParams(stop=("\n\n",), seed=7, top_p=0.9, repeat_penalty=1.1)
    text, _ = collect(provider(client).stream(CompletionPrompt("Soru: x\nCevap:"), params))
    assert text == "devam"
    call = client.calls[0]
    assert call["raw"] is True
    assert call["options"]["stop"] == ["\n\n"]
    assert call["options"]["seed"] == 7


def test_iptal_akisi_keser() -> None:
    client = FakeClient(["a", "b", "c", "d"])
    cancel = threading.Event()
    events = []
    for event in provider(client).stream(messages(("user", "x")), GenerationParams(), cancel):
        events.append(event)
        if isinstance(event, TokenEvent) and event.text == "b":
            cancel.set()
    assert [e.text for e in events if isinstance(e, TokenEvent)] == ["a", "b"]
    assert isinstance(events[-1], DoneEvent)
    assert events[-1].usage.stop_reason == "cancelled"
    assert client.closed


def test_ureteci_kapatmak_baglantiyi_kapatir() -> None:
    client = FakeClient(["a", "b", "c"])
    stream = provider(client).stream(messages(("user", "x")), GenerationParams())
    next(stream)
    stream.close()
    assert client.closed


def test_hata_eslemeleri() -> None:
    with pytest.raises(OllamaUnavailableError):
        collect(
            provider(FakeClient([], ConnectionError("x"))).stream(messages(), GenerationParams())
        )
    with pytest.raises(ModelMissingError):
        collect(
            provider(FakeClient([], Status404Error("model 'ministral-3:3b' not found"))).stream(
                messages(), GenerationParams()
            )
        )


def test_model_listesi_ve_yuklu_mu() -> None:
    client = FakeClient([])
    installed = list_ollama_models("http://x", client)
    assert model_installed(installed, "embeddinggemma")
    assert model_installed(installed, "ministral-3:3b")
    assert not model_installed(installed, "ministral-3:8b")
    assert provider(client).is_loaded()


@pytest.mark.ollama
def test_gercek_ollama_akis_iptal_bosaltma(settings: Settings) -> None:
    llm = OllamaProvider("ministral-3:3b", settings.ollama_host, keep_alive="5m")
    prompt = messages(("user", "Türkiye'nin başkenti neresidir? Tek kelimeyle cevap ver."))
    text, usage = collect(llm.stream(prompt, GenerationParams(max_tokens=20, seed=1)))
    assert "Ankara" in text
    assert usage.completion_tokens and usage.prompt_tokens
    assert usage.ttft_ms is not None and usage.total_ms is not None
    assert usage.ttft_ms < usage.total_ms

    cancel = threading.Event()
    long_prompt = messages(("user", "1'den 200'e kadar sayıları virgülle yaz."))
    tokens = 0
    for event in llm.stream(long_prompt, GenerationParams(max_tokens=400), cancel):
        if isinstance(event, TokenEvent):
            tokens += 1
            if tokens == 5:
                cancel.set()
        else:
            assert event.usage.stop_reason == "cancelled"
    assert tokens == 5

    assert llm.is_loaded()
    llm.unload()
    assert not llm.is_loaded()


def test_gpu_katman_sayisi_verilince_gonderilir() -> None:
    client = FakeClient(["a"])
    llm = OllamaProvider("ministral-3:8b", "http://x", num_gpu=28, client=client)
    collect(llm.stream(messages(("user", "x")), GenerationParams()))
    assert client.calls[0]["options"]["num_gpu"] == 28
