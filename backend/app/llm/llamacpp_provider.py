"""llama.cpp sağlayıcısı (F3.2): BİLGE 9B Base, llama-server'ın `/completion` ucu.

BİLGE bir Base model: sohbet şablonu yok, mesaj listesi anlamaz. Ona düz metin (few-shot
istem) verilir ve model devamını yazar; durdurma dizgileri (stop) cevabı keser (F0.6).
Akış: sunucu her token için `data: {"content": "...", "stop": false}` satırı gönderir,
sonuncusu `"stop": true` ile birlikte token sayılarını ve süreleri taşır.
"""

import json
import threading
import time
from collections.abc import Iterator
from typing import Any

import httpx

from app.core.errors import ProviderError
from app.llm.base import (
    ChatPrompt,
    DoneEvent,
    GenerationParams,
    Prompt,
    StreamEvent,
    TokenEvent,
    Usage,
)

# llama-server stop_type → ortak durma sebebi
_STOP_TYPES = {"eos": "stop", "word": "stop", "limit": "length"}


class LlamaCppProvider:
    def __init__(
        self,
        base_url: str,
        *,
        label: str = "bilge-9b",
        default_max_tokens: int = 160,
        client: httpx.Client | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.label = label
        self.default_max_tokens = default_max_tokens
        self._client = client if client is not None else httpx.Client(timeout=None)

    @property
    def name(self) -> str:
        return f"llamacpp:{self.label}"

    def _payload(self, text: str, params: GenerationParams) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "prompt": text,
            "stream": True,
            "n_predict": params.max_tokens or self.default_max_tokens,
            "temperature": params.temperature,
            "stop": list(params.stop),
            "cache_prompt": True,
        }
        if params.seed is not None:
            payload["seed"] = params.seed
        if params.top_p is not None:
            payload["top_p"] = params.top_p
        if params.repeat_penalty is not None:
            payload["repeat_penalty"] = params.repeat_penalty
        return payload

    def stream(
        self,
        prompt: Prompt,
        params: GenerationParams,
        cancel: threading.Event | None = None,
    ) -> Iterator[StreamEvent]:
        if isinstance(prompt, ChatPrompt):
            raise ProviderError(
                detail="BİLGE Base model sohbet mesajı değil, düz metin istem alır."
            )
        started = time.perf_counter()
        first_token_at: float | None = None
        final: dict[str, Any] = {}
        stop_reason = ""
        try:
            with self._client.stream(
                "POST", f"{self.base_url}/completion", json=self._payload(prompt.text, params)
            ) as response:
                if response.status_code != 200:
                    response.read()
                    raise ProviderError(
                        detail=f"llama-server {response.status_code}: {response.text[:300]}"
                    )
                for line in response.iter_lines():
                    if cancel is not None and cancel.is_set():
                        stop_reason = "cancelled"
                        break
                    if not line.startswith("data: "):
                        continue
                    data = json.loads(line[len("data: ") :])
                    text = data.get("content", "")
                    if text:
                        if first_token_at is None:
                            first_token_at = time.perf_counter()
                        yield TokenEvent(text)
                    if data.get("stop"):
                        final = data
                        break
        except httpx.HTTPError as exc:
            raise ProviderError(
                detail=f"llama-server'a ulaşılamadı ({type(exc).__name__}: {exc})",
                user_message="BİLGE sunucusuna ulaşılamadı. Modeli yeniden seçmeyi dene.",
            ) from exc
        if not stop_reason:
            stop_reason = _STOP_TYPES.get(str(final.get("stop_type", "")), "stop")
        timings = final.get("timings") or {}
        yield DoneEvent(
            Usage(
                prompt_tokens=_opt_int(timings.get("prompt_n", final.get("tokens_evaluated"))),
                completion_tokens=_opt_int(
                    timings.get("predicted_n", final.get("tokens_predicted"))
                ),
                ttft_ms=(first_token_at - started) * 1000 if first_token_at else None,
                total_ms=(time.perf_counter() - started) * 1000,
                stop_reason=stop_reason,
            )
        )

    def close(self) -> None:
        self._client.close()


def _opt_int(value: Any) -> int | None:
    return int(value) if value is not None else None
