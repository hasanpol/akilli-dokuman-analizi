"""llama.cpp embedding istemcisi (F11): embeddinggemma'yı `llama-server --embedding` ile çalıştırır.

Neden? F11.1 ölçümü: Ollama 0.40 embedding isteklerini dizi dizi işliyor (her metin için ayrı
tokenize çağrısı); paket boyu ve eşzamanlı istek hızı değiştirmedi (saniyede ~47 parça).
llama-server aynı modeli gerçek paketlerle ve paralel slotlarla çalıştırır (saniyede ~230
parça, 112 sayfa 14 sn → 3 sn).

Bir fark daha var: Ollama'nın embeddinggemma dosyasında modelin son iki katmanı (dense
projeksiyon) yok; llama.cpp modelin tam hâlini çalıştırır. Bu yüzden vektörler Ollama'nınkinden
farklıdır ve bu yol arama ölçümünden (PLAN §5.4) geçmeden varsayılan olamaz.

İstek: OpenAI uyumlu `POST /v1/embeddings`; paketler birden çok iş parçacığıyla aynı anda
gönderilir (sunucunun `-np` slot sayısı kadar). Vektörler birim uzunluğa getirilir.
"""

import json
import math
import urllib.error
import urllib.request
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor

from app.core.errors import EmbeddingUnavailableError


class LlamaCppEmbedder:
    def __init__(
        self,
        url: str,
        *,
        model_name: str = "embeddinggemma-bf16",
        batch_size: int = 32,
        workers: int = 8,
        query_prefix: str = "",
        document_prefix: str = "",
        timeout: float = 120.0,
    ) -> None:
        if batch_size < 1 or workers < 1:
            raise ValueError("batch_size ve workers en az 1 olmalı.")
        self.url = url.rstrip("/")
        self.model_name = model_name
        self.batch_size = batch_size
        self.workers = workers
        self.query_prefix = query_prefix
        self.document_prefix = document_prefix
        self.timeout = timeout

    @property
    def name(self) -> str:
        return f"llamacpp:{self.model_name}|q={self.query_prefix!r}|d={self.document_prefix!r}"

    def _embed(self, texts: list[str]) -> list[list[float]]:
        body = json.dumps({"input": texts, "model": self.model_name}).encode("utf-8")
        request = urllib.request.Request(
            self.url + "/v1/embeddings", body, {"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                data = json.load(response)["data"]
        except (urllib.error.URLError, OSError, KeyError, ValueError) as exc:
            raise EmbeddingUnavailableError(detail=f"{self.url}: {exc}") from exc
        rows = [item["embedding"] for item in sorted(data, key=lambda item: item["index"])]
        if len(rows) != len(texts):
            raise EmbeddingUnavailableError(
                detail=f"{len(texts)} metin gönderildi, {len(rows)} vektör geldi."
            )
        return [_unit(row) for row in rows]

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        prepared = [self.document_prefix + t for t in texts]
        groups = [
            prepared[start : start + self.batch_size]
            for start in range(0, len(prepared), self.batch_size)
        ]
        if len(groups) <= 1:
            return self._embed(groups[0]) if groups else []
        with ThreadPoolExecutor(min(self.workers, len(groups))) as pool:
            parts = list(pool.map(self._embed, groups))
        return [vector for part in parts for vector in part]

    def embed_query(self, text: str) -> list[float]:
        return self._embed([self.query_prefix + text])[0]


def _unit(vector: Sequence[float]) -> list[float]:
    norm = math.sqrt(sum(x * x for x in vector)) or 1.0
    return [float(x) / norm for x in vector]
