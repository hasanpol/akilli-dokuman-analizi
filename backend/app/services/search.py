"""Laboratuvar araması (F4.2): bir sorunun arama hattında neler yaşadığını gösterir.

Jüriye iç işleyişi göstermek için (PLAN §6.1, F7.3). Bir sorgu için:
  - her arama yönteminin (dense, BM25, hibrit) sıralaması, skorları ve süresi,
  - uygulamanın kullandığı yöntemin ilk k parçası → modele gidecek kaynaklar,
  - seçili modelin istem şablonuyla kurulmuş istem (önizleme) ve tahmini token sayısı.
Model çağrılmaz; yalnız arama ve istem kurma yapılır. v1'deki "Arama Denemesi"nin yerine.
"""

import time
from collections.abc import Mapping
from dataclasses import dataclass

from app.core.config import Settings
from app.core.errors import ModelUnavailableError
from app.llm.base import ChatPrompt, Prompt
from app.llm.registry import BY_ID
from app.rag.embedding import Embedder
from app.rag.prompting import BuiltPrompt, build_prompt, estimate_tokens, get_template
from app.rag.retrieval import Reranker, Retriever, build_retriever
from app.rag.retrieval.factory import LibraryStore
from app.rag.types import ScoredChunk

COMPARED_METHODS = ("dense", "bm25", "hybrid")


@dataclass(frozen=True)
class MethodResult:
    method: str  # ayardaki ad: dense | bm25 | hybrid | mmr
    name: str  # ayrıntılı ad, ör. "hybrid(dense+bm25-stem5)"
    elapsed_ms: float
    hits: list[ScoredChunk]


@dataclass(frozen=True)
class SearchResult:
    query: str
    active_method: str
    k: int
    results: list[MethodResult]
    built: BuiltPrompt
    prompt_tokens_estimate: int


def prompt_as_text(prompt: Prompt) -> str:
    """İstemin okunur düz hâli (tahmini token sayısı için)."""
    if isinstance(prompt, ChatPrompt):
        return "\n\n".join(m.content for m in prompt.messages)
    return prompt.text


class SearchService:
    def __init__(self, settings: Settings, retrievers: Mapping[str, Retriever]) -> None:
        self.settings = settings
        self.retrievers = dict(retrievers)

    @classmethod
    def build(
        cls,
        settings: Settings,
        store: LibraryStore,
        embedder: Embedder,
        reranker: Reranker | None = None,
    ) -> "SearchService":
        methods = list(COMPARED_METHODS)
        if settings.retriever not in methods:
            methods.append(settings.retriever)
        retrievers = {
            m: build_retriever(
                settings.model_copy(update={"retriever": m}), store, embedder, reranker
            )
            for m in methods
        }
        return cls(settings, retrievers)

    def run(
        self,
        query: str,
        scope: list[str] | None = None,
        k: int | None = None,
        depth: int = 10,
        model_id: str | None = None,
    ) -> SearchResult:
        """`scope` None ise bütün kütüphane. `depth`: yöntem başına gösterilecek sıra sayısı."""
        model = model_id or self.settings.default_model
        if model not in BY_ID:
            raise ModelUnavailableError(detail=f"Bilinmeyen model: {model}")
        spec = BY_ID[model]
        top_k = k or self.settings.top_k_for(spec.id)

        results = []
        for method, retriever in self.retrievers.items():
            started = time.perf_counter()
            hits = retriever.retrieve(query, max(depth, top_k), scope)
            elapsed = round((time.perf_counter() - started) * 1000, 1)
            results.append(MethodResult(method, retriever.name, elapsed, hits))

        active = self.settings.retriever
        chosen = next(r for r in results if r.method == active).hits[:top_k]
        s = self.settings
        template_key = s.prompt_chat_for(spec.id) if spec.family == "chat" else s.prompt_base
        num_ctx = s.llama_server_ctx if spec.provider == "llamacpp" else s.num_ctx
        built = build_prompt(get_template(template_key), query, chosen, (), num_ctx)
        return SearchResult(
            query=query,
            active_method=active,
            k=top_k,
            results=results,
            built=built,
            prompt_tokens_estimate=estimate_tokens(prompt_as_text(built.prompt)),
        )
