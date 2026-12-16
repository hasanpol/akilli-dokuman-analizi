"""Ollama sağlayıcısı (F3.1): Ministral 3B / 8B.

v1 `ChatOllama(model, temperature, num_ctx=4096)` kullanıyordu; burada `ollama.Client.chat`
doğrudan, akışla (stream) çağrılır. Eklenenler: ilk token süresi ve token sayıları (Ollama'nın
son yanıt parçasındaki `prompt_eval_count` / `eval_count`), iptal, `keep_alive` (model ne kadar
bellekte kalsın) ve bellekten boşaltma (`unload`, VRAM politikası V2).
"""

import threading
import time
from collections.abc import Iterator
from typing import Any

import ollama

from app.core.errors import ProviderError, map_ollama_error
from app.llm.base import (
    ChatPrompt,
    CompletionPrompt,
    DoneEvent,
    GenerationParams,
    Prompt,
    StreamEvent,
    TokenEvent,
    Usage,
    as_dicts,
)

_DONE_REASONS = {"stop": "stop", "length": "length"}


class OllamaProvider:
    def __init__(
        self,
        model: str,
        host: str,
        *,
        num_ctx: int = 4096,
        keep_alive: str | float = "30m",
        num_gpu: int | None = None,
        client: Any = None,
    ) -> None:
        self.model = model
        self.num_ctx = num_ctx
        self.keep_alive = keep_alive
        self.num_gpu = num_gpu
        self._client: Any = client if client is not None else ollama.Client(host=host)

    @property
    def name(self) -> str:
        return f"ollama:{self.model}"

    def _options(self, params: GenerationParams) -> dict[str, Any]:
        options: dict[str, Any] = {"temperature": params.temperature, "num_ctx": self.num_ctx}
        if self.num_gpu is not None:
            options["num_gpu"] = self.num_gpu
        if params.max_tokens is not None:
            options["num_predict"] = params.max_tokens
        if params.stop:
            options["stop"] = list(params.stop)
        if params.seed is not None:
            options["seed"] = params.seed
        if params.top_p is not None:
            options["top_p"] = params.top_p
        if params.repeat_penalty is not None:
            options["repeat_penalty"] = params.repeat_penalty
        return options

    def _open(self, prompt: Prompt, params: GenerationParams) -> Iterator[Any]:
        options = self._options(params)
        if isinstance(prompt, ChatPrompt):
            stream: Iterator[Any] = self._client.chat(
                model=self.model,
                messages=as_dicts(prompt.messages),
                stream=True,
                options=options,
                keep_alive=self.keep_alive,
            )
        elif isinstance(prompt, CompletionPrompt):
            # raw=True: Ollama sohbet şablonu eklemez, metin olduğu gibi devam ettirilir.
            stream = self._client.generate(
                model=self.model,
                prompt=prompt.text,
                raw=True,
                stream=True,
                options=options,
                keep_alive=self.keep_alive,
            )
        else:  # pragma: no cover - tip sistemi engeller
            raise ProviderError(detail=f"Bilinmeyen istem türü: {type(prompt).__name__}")
        return stream

    def stream(
        self,
        prompt: Prompt,
        params: GenerationParams,
        cancel: threading.Event | None = None,
    ) -> Iterator[StreamEvent]:
        started = time.perf_counter()
        first_token_at: float | None = None
        last: Any = None
        stop_reason = ""
        stream: Iterator[Any] | None = None
        try:
            stream = self._open(prompt, params)
            for chunk in stream:
                last = chunk
                if cancel is not None and cancel.is_set():
                    stop_reason = "cancelled"
                    break
                text = chunk["message"]["content"] if "message" in chunk else chunk["response"]
                if text:
                    if first_token_at is None:
                        first_token_at = time.perf_counter()
                    yield TokenEvent(text)
        except GeneratorExit:
            stop_reason = "cancelled"
            raise
        except Exception as exc:
            raise map_ollama_error(exc, self.model) from exc
        finally:
            close = getattr(stream, "close", None)
            if close is not None:
                close()  # bağlantıyı kapat: Ollama üretimi durdurur
        if not stop_reason and last is not None:
            stop_reason = _DONE_REASONS.get(str(last.get("done_reason") or ""), "stop")
        yield DoneEvent(
            Usage(
                prompt_tokens=_int(last, "prompt_eval_count"),
                completion_tokens=_int(last, "eval_count"),
                ttft_ms=(first_token_at - started) * 1000 if first_token_at else None,
                total_ms=(time.perf_counter() - started) * 1000,
                stop_reason=stop_reason,
            )
        )

    # ---------------------------------------------------------------- bellek yönetimi
    def unload(self) -> None:
        """Modeli GPU belleğinden hemen boşaltır (keep_alive=0)."""
        try:
            self._client.generate(model=self.model, prompt="", keep_alive=0)
        except Exception as exc:
            raise map_ollama_error(exc, self.model) from exc

    def is_loaded(self) -> bool:
        try:
            running = self._client.ps()
        except Exception as exc:
            raise map_ollama_error(exc, self.model) from exc
        return any(_same_model(m["model"], self.model) for m in running["models"])


def _int(chunk: Any, key: str) -> int | None:
    if chunk is None:
        return None
    value = chunk.get(key) if hasattr(chunk, "get") else None
    return int(value) if value is not None else None


def _same_model(listed: str, wanted: str) -> bool:
    """Ollama etiketsiz adları "ad:latest" diye listeler; iki yazım da aynı model."""

    def norm(name: str) -> str:
        return name if ":" in name else f"{name}:latest"

    return norm(listed) == norm(wanted)


def list_ollama_models(host: str, client: Any = None) -> set[str]:
    """Ollama'da indirilmiş modellerin adları (ör. "ministral-3:3b", "embeddinggemma:latest")."""
    c: Any = client if client is not None else ollama.Client(host=host)
    try:
        return {m["model"] for m in c.list()["models"]}
    except Exception as exc:
        raise map_ollama_error(exc) from exc


def model_installed(installed: set[str], wanted: str) -> bool:
    return any(_same_model(name, wanted) for name in installed)
