"""Ayarlardan arama yöntemini kurar. Uygulama ve ölçüm betikleri aynı fabrikayı kullanır."""

from typing import Protocol

from app.core.config import Settings
from app.rag.embedding import Embedder
from app.rag.retrieval.base import ChunkSource, EmbeddingSource, Retriever, VectorIndex
from app.rag.retrieval.dense import DenseRetriever
from app.rag.retrieval.hybrid import HybridRetriever
from app.rag.retrieval.lexical import BM25Retriever
from app.rag.retrieval.mmr import MMRRetriever
from app.rag.retrieval.neighbors import ChunkLookup, NeighborRetriever
from app.rag.retrieval.reranked import RerankedRetriever
from app.rag.retrieval.reranker import Reranker
from app.rag.retrieval.superseded import SupersededFilter


class LibraryStore(VectorIndex, ChunkSource, EmbeddingSource, ChunkLookup, Protocol):
    """Bütün arama yöntemlerinin ihtiyacı: storage.VectorStore bunları sağlar."""


def build_retriever(
    settings: Settings,
    store: LibraryStore,
    embedder: Embedder,
    reranker: Reranker | None = None,
) -> Retriever:
    """`reranker` yalnız "rerank" yönteminde kullanılır; None ise sıralayıcısız çalışır."""
    base = _base_retriever(settings, store, embedder, reranker)
    if settings.skip_superseded:
        base = SupersededFilter(base, store)
    if settings.context_neighbors > 0:
        return NeighborRetriever(base, store, settings.context_neighbors)
    return base


def _base_retriever(
    settings: Settings, store: LibraryStore, embedder: Embedder, reranker: Reranker | None
) -> Retriever:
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
        case "rerank":
            return RerankedRetriever([dense, BM25Retriever(store, settings.bm25_stem)], reranker)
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
