"""Ollama embedding istemcisi.

v1 `langchain_ollama.OllamaEmbeddings` kullanıyordu; o da arka planda `ollama.Client.embed`
çağırır. Burada aynı çağrı doğrudan yapılıyor, yani önekler boşken vektörler v1 ile aynıdır.
Eklenenler:
  - Paketleme: çok parça tek istekte değil, `batch_size`'lık gruplar hâlinde gönderilir.
  - Görev önekleri (PLAN B6): sorgu ve doküman metnine ayrı önek eklenebilir. Varsayılan
    boş; açılıp açılmayacağına F2 değerlendirmesi karar verir.
  - CPU modu (PLAN V4): `num_gpu=0` verilirse model CPU'da çalışır.
  - Hatalar `map_ollama_error` ile Türkçe uygulama hatalarına çevrilir.
"""

from collections.abc import Sequence
from typing import Any

import ollama

from app.core.config import Settings
from app.core.errors import map_ollama_error
from app.rag.embedding.base import Embedder


class OllamaEmbedder:
    def __init__(
        self,
        model: str,
        host: str,
        *,
        batch_size: int = 32,
        query_prefix: str = "",
        document_prefix: str = "",
        num_gpu: int | None = None,
        keep_alive: str | None = None,
        client: Any = None,
    ) -> None:
        if batch_size < 1:
            raise ValueError("batch_size en az 1 olmalı.")
        self.model = model
        self.batch_size = batch_size
        self.query_prefix = query_prefix
        self.document_prefix = document_prefix
        self.num_gpu = num_gpu
        self.keep_alive = keep_alive
        # client dışarıdan verilebilir (testlerde sahte istemci).
        self._client: Any = client if client is not None else ollama.Client(host=host)

    @property
    def name(self) -> str:
        return f"ollama:{self.model}|q={self.query_prefix!r}|d={self.document_prefix!r}"

    def _options(self) -> dict[str, Any] | None:
        return {"num_gpu": self.num_gpu} if self.num_gpu is not None else None

    def _embed(self, texts: list[str]) -> list[list[float]]:
        try:
            extra = {"keep_alive": self.keep_alive} if self.keep_alive is not None else {}
            response = self._client.embed(
                model=self.model, input=texts, options=self._options(), **extra
            )
        except Exception as exc:
            raise map_ollama_error(exc, self.model) from exc
        vectors = [list(map(float, v)) for v in response["embeddings"]]
        if len(vectors) != len(texts):
            raise map_ollama_error(
                RuntimeError(f"{len(texts)} metin gönderildi, {len(vectors)} vektör geldi."),
                self.model,
            )
        return vectors

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        prepared = [self.document_prefix + t for t in texts]
        vectors: list[list[float]] = []
        for start in range(0, len(prepared), self.batch_size):
            vectors.extend(self._embed(prepared[start : start + self.batch_size]))
        return vectors

    def embed_query(self, text: str) -> list[float]:
        return self._embed([self.query_prefix + text])[0]


def build_embedder(settings: Settings) -> Embedder:
    """Ayarlardan embedder kurar (uygulamanın tek giriş noktası)."""
    if settings.embedding_backend == "llamacpp":
        from app.rag.embedding.llamacpp import LlamaCppEmbedder

        return LlamaCppEmbedder(
            settings.embedding_server_url,
            batch_size=settings.ingest_batch_size,
            workers=settings.embedding_workers,
            query_prefix=settings.embed_query_prefix,
            document_prefix=settings.embed_document_prefix,
        )
    if settings.embedding_backend != "ollama":
        raise ValueError(f"Bilinmeyen embedding arka ucu: {settings.embedding_backend!r}")
    return OllamaEmbedder(
        settings.embedding_model,
        settings.ollama_host,
        batch_size=settings.ingest_batch_size,
        query_prefix=settings.embed_query_prefix,
        document_prefix=settings.embed_document_prefix,
        num_gpu=settings.embed_num_gpu,
        keep_alive=settings.embed_keep_alive,
    )
