"""llama.cpp sağlayıcısı (F3.2, F14.1): llama-server'ın iki ucu.

  - Düz metin istem (BİLGE 9B Base) → `/completion`: model sohbet şablonu bilmez, metnin
    devamını yazar; durdurma dizgileri cevabı keser (F0.6).
  - Mesaj listesi (Ministral 8B) → `/v1/chat/completions`: modelin kendi sohbet şablonu
    sunucuda uygulanır (`--jinja`).
İkisi de akışla gelir: her satır `data: {...}`. `/completion`'da sonuncusu `"stop": true`,
sohbet ucunda `data: [DONE]`. Token sayıları son parçadaki `timings` alanındadır.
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
    as_dicts,
)

# llama-server stop_type → ortak durma sebebi
_STOP_TYPES = {"eos": "stop", "word": "stop", "limit": "length"}
_FINISH_REASONS = {"stop": "stop", "length": "length"}


class LlamaCppProvider:
    def __init__(
        self,
        base_url: str,
        *,
        label: str = "bilge-9b",
        default_max_tokens: int = 160,
        display_name: str = "BİLGE",
        client: httpx.Client | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.label = label
        self.default_max_tokens = default_max_tokens
        self.display_name = display_name
        self._client = client if client is not None else httpx.Client(timeout=None)

    @property
    def name(self) -> str:
        return f"llamacpp:{self.label}"

    def _options(self, params: GenerationParams) -> dict[str, Any]:
        options: dict[str, Any] = {
            "stream": True,
            "temperature": params.temperature,
            "stop": list(params.stop),
            "cache_prompt": True,  # istemin değişmeyen başı (talimat, örnekler) yeniden okunmaz
        }
        optional = {
            "seed": params.seed,
            "top_p": params.top_p,
            "repeat_penalty": params.repeat_penalty,
            "grammar": params.grammar,
        }
        options.update({key: value for key, value in optional.items() if value is not None})
        return options

    def _request(self, prompt: Prompt, params: GenerationParams) -> tuple[str, dict[str, Any]]:
        """(uç, istek gövdesi)"""
        options = self._options(params)
        limit = params.max_tokens or self.default_max_tokens
        if isinstance(prompt, ChatPrompt):
            return "/v1/chat/completions", {
                "messages": as_dicts(prompt.messages),
                "max_tokens": limit,
                "stream_options": {"include_usage": True},
                **options,
            }
        return "/completion", {"prompt": prompt.text, "n_predict": limit, **options}

    def stream(
        self,
        prompt: Prompt,
        params: GenerationParams,
        cancel: threading.Event | None = None,
    ) -> Iterator[StreamEvent]:
        started = time.perf_counter()
        first_token_at: float | None = None
        timings: dict[str, Any] = {}
        stop_reason = ""
        path, payload = self._request(prompt, params)
        try:
            with self._client.stream("POST", f"{self.base_url}{path}", json=payload) as response:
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
                    body = line[len("data: ") :]
                    if body.strip() == "[DONE]":
                        break
                    data = json.loads(body)
                    text, reason = _read_chunk(data)
                    if data.get("timings"):
                        timings = data["timings"]
                    if text:
                        if first_token_at is None:
                            first_token_at = time.perf_counter()
                        yield TokenEvent(text)
                    if reason:
                        stop_reason = reason
                    if data.get("stop"):
                        timings = timings or {
                            "prompt_n": data.get("tokens_evaluated"),
                            "predicted_n": data.get("tokens_predicted"),
                        }
                        break
        except httpx.HTTPError as exc:
            raise ProviderError(
                detail=f"llama-server'a ulaşılamadı ({type(exc).__name__}: {exc})",
                user_message=f"{self.display_name} sunucusuna ulaşılamadı. Soruyu yeniden gönder; "
                "düzelmezse modeli yeniden seç.",
            ) from exc
        yield DoneEvent(
            Usage(
                prompt_tokens=_prompt_tokens(timings),
                completion_tokens=_opt_int(timings.get("predicted_n")),
                ttft_ms=(first_token_at - started) * 1000 if first_token_at else None,
                total_ms=(time.perf_counter() - started) * 1000,
                stop_reason=stop_reason or "stop",
            )
        )

    def close(self) -> None:
        self._client.close()


def _read_chunk(data: dict[str, Any]) -> tuple[str, str]:
    """Akış parçasından (metin, durma sebebi). Sebep yalnız son parçada dolu."""
    if "choices" in data:  # sohbet ucu
        if not data["choices"]:
            return "", ""  # yalnız kullanım bilgisi taşıyan son parça
        choice = data["choices"][0]
        text = (choice.get("delta") or {}).get("content") or ""
        finish = choice.get("finish_reason")
        return text, _FINISH_REASONS.get(str(finish), "stop") if finish else ""
    reason = _STOP_TYPES.get(str(data.get("stop_type", "")), "stop") if data.get("stop") else ""
    return data.get("content", ""), reason


def _prompt_tokens(timings: dict[str, Any]) -> int | None:
    """İstemin bütünü: yeni okunan + önbellekten gelen token."""
    read = _opt_int(timings.get("prompt_n"))
    return read + int(timings.get("cache_n") or 0) if read is not None else None


def _opt_int(value: Any) -> int | None:
    return int(value) if value is not None else None
