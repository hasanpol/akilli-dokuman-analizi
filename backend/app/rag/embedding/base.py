"""Embedder arayüzü.

Servisler somut sınıfı değil bu protokolü bilir. Böylece testlerde Ollama'ya gerek
duymayan sahte bir embedder verilebilir; F2 deneylerinde başka bir model denenebilir.
"""

from collections.abc import Sequence
from typing import Protocol


class Embedder(Protocol):
    @property
    def name(self) -> str:
        """Ayarları özetleyen kimlik (model + önekler). `index_version` bunu kullanır."""
        ...

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        """Doküman parçalarını vektöre çevirir (sıra korunur)."""
        ...

    def embed_query(self, text: str) -> list[float]:
        """Bir arama sorgusunu vektöre çevirir."""
        ...
