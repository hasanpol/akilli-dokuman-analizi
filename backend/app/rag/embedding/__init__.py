"""Embedding: metni vektöre çeviren katman (F1.5)."""

from app.rag.embedding.base import Embedder
from app.rag.embedding.ollama import OllamaEmbedder, build_embedder

__all__ = ["Embedder", "OllamaEmbedder", "build_embedder"]
