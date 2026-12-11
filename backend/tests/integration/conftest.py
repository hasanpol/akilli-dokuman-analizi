"""Bütünleşme testleri için ortak parçalar: sahte embedder ve servis kurucu."""

import hashlib
from collections.abc import Callable, Sequence

import pytest

from app.core.config import Settings
from app.core.errors import OllamaUnavailableError
from app.services.ingestion import IngestionService, build_ingestion_service


class FakeEmbedder:
    """Ollama'sız embedder: metnin özetinden 8 boyutlu sabit bir vektör üretir.

    `fail_on_call` verilirse o numaralı çağrıda (1'den başlar) Ollama kapanmış gibi hata atar.
    """

    def __init__(self, fail_on_call: int | None = None, name: str = "fake") -> None:
        self.calls = 0
        self.fail_on_call = fail_on_call
        self._name = name

    @property
    def name(self) -> str:
        return self._name

    @staticmethod
    def _vector(text: str) -> list[float]:
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        return [b / 255 for b in digest[:8]]

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        self.calls += 1
        if self.fail_on_call is not None and self.calls == self.fail_on_call:
            raise OllamaUnavailableError(detail="test: bağlantı koptu")
        return [self._vector(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vector(text)


ServiceFactory = Callable[..., IngestionService]


@pytest.fixture
def make_service(settings: Settings) -> ServiceFactory:
    """Geçici data/ klasöründe, sahte embedder'lı bir yükleme servisi kurar."""

    def factory(
        fail_on_call: int | None = None, name: str = "fake", **overrides: object
    ) -> IngestionService:
        """overrides: ayar değişikliği, ör. chunk_size=300 (aynı geçici data/ klasörü)."""
        configured = settings.model_copy(update=overrides) if overrides else settings
        return build_ingestion_service(configured, FakeEmbedder(fail_on_call, name))

    return factory
