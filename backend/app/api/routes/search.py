"""POST /api/search: Laboratuvar araması (model çağrılmaz)."""

from fastapi import APIRouter

from app.api.deps import ServicesDep, require_documents
from app.api.schemas.common import ERROR_RESPONSES
from app.api.schemas.conversations import SourceOut
from app.api.schemas.search import (
    MethodResultOut,
    PromptMessageOut,
    SearchHitOut,
    SearchIn,
    SearchOut,
)
from app.llm.base import ChatPrompt
from app.services.chat import source_payload

router = APIRouter(tags=["laboratuvar"], responses=ERROR_RESPONSES)


@router.post("/search", response_model=SearchOut)
def search(body: SearchIn, services: ServicesDep) -> SearchOut:
    """Dense, BM25 ve hibrit sıralar + modele gidecek parçalar + istem önizlemesi."""
    if body.scope is not None:
        require_documents(services, body.scope)
    result = services.search.run(body.query, body.scope, body.k, body.depth, body.model_id)
    prompt = result.built.prompt
    return SearchOut(
        query=result.query,
        active_method=result.active_method,
        k=result.k,
        results=[
            MethodResultOut(
                method=r.method,
                name=r.name,
                active=r.method == result.active_method,
                elapsed_ms=r.elapsed_ms,
                hits=[SearchHitOut.of(rank, hit) for rank, hit in enumerate(r.hits, start=1)],
            )
            for r in result.results
        ],
        sources=[SourceOut.model_validate(source_payload(s)) for s in result.built.sources],
        prompt_version=result.built.template_key,
        prompt_messages=(
            [PromptMessageOut(role=m.role, content=m.content) for m in prompt.messages]
            if isinstance(prompt, ChatPrompt)
            else []
        ),
        prompt_text="" if isinstance(prompt, ChatPrompt) else prompt.text,
        prompt_tokens_estimate=result.prompt_tokens_estimate,
    )
