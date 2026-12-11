"""Ayarlardan arama yöntemini kurar. Uygulama ve ölçüm betikleri aynı fabrikayı kullanır."""

from typing import Protocol

from app.core.config import Settings
from app.rag.embedding import Embedder
from app.rag.retrieval.base import ChunkSource, EmbeddingSource, Retriever, VectorIndex
from app.rag.retrieval.dense import DenseRetriever
from app.rag.retrieval.hybrid import HybridRetriever
from app.rag.retrieval.lexical import BM25Retriever
from app.rag.retrieval.mmr import MMRRetriever


class LibraryStore(VectorIndex, ChunkSource, EmbeddingSource, Protocol):
    """Bütün arama yöntemlerinin ihtiyacı: storage.VectorStore bunları sağlar."""


def build_retriever(settings: Settings, store: LibraryStore, embedder: Embedder) -> Retriever:
    dense = DenseRetriever(store, embedder, settings.vector_distance)
    match settings.retriever:
        case "dense":
            return dense
        case "bm25":
            return BM25Retriever(store, settings.bm25_stem)
        case "hybrid":
            return HybridRetriever(
                [dense, BM25Retriever(store, settings.bm25_stem)],
                settings.hybrid_candidates,
                settings.rrf_k,
            )
        case "mmr":
            return MMRRetriever(
                store,
                store,
                embedder,
                settings.vector_distance,
                settings.hybrid_candidates,
                settings.mmr_lambda,
            )
    raise ValueError(f"Bilinmeyen arama yöntemi: {settings.retriever!r}")
