"""İstem kurucu (F3.4): şablon + soru + kaynaklar + geçmiş → modele gidecek istem.

- chat ailesi: [sistem] + geçmiş (son soru-cevaplar) + [kullanıcı mesajı] (v1 ile aynı düzen).
- base ailesi (BİLGE): tek düz metin; geçmiş eklenmez (few-shot biçimini bozar).
Token bütçesi: num_ctx − cevap payı − şablon ve geçmişin tahmini boyu. Kalan kaynaklara ayrılır.
Cevap payı en az 512 token; şablon daha uzun cevap istiyorsa (ör. rag_analysis, 900) o kadar
(F10.5). Var olan şablonların sınırı ≤ 512 olduğu için onların bütçesi değişmedi.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from app.llm.base import ChatPrompt, CompletionPrompt, GenerationParams, Message, Prompt
from app.rag.prompting.context import SourceRef, build_sources, estimate_tokens
from app.rag.prompting.templates import PromptTemplate
from app.rag.types import ScoredChunk

ANSWER_RESERVE_TOKENS = 512


@dataclass(frozen=True)
class BuiltPrompt:
    prompt: Prompt
    sources: list[SourceRef]
    template_key: str
    stop: tuple[str, ...]
    max_tokens: int | None

    def params(self, base: GenerationParams) -> GenerationParams:
        """Şablonun durdurma dizgileri ve token sınırı genel ayarların üstüne yazılır."""
        return GenerationParams(
            temperature=base.temperature,
            max_tokens=self.max_tokens if self.max_tokens is not None else base.max_tokens,
            stop=self.stop or base.stop,
            seed=base.seed,
            top_p=base.top_p,
            repeat_penalty=base.repeat_penalty,
        )


def _fill(text: str, question: str, sources: str) -> str:
    return text.replace("{{sources}}", sources).replace("{{question}}", question)


def build_prompt(
    template: PromptTemplate,
    question: str,
    hits: Sequence[ScoredChunk] = (),
    history: Sequence[Message] = (),
    num_ctx: int = 4096,
) -> BuiltPrompt:
    use_history = template.family == "chat"
    fixed = "".join(template.sections.values()) + question
    if use_history:
        fixed += "".join(m.content for m in history)
    reserve = max(ANSWER_RESERVE_TOKENS, template.max_tokens or 0)
    budget = num_ctx - reserve - estimate_tokens(fixed)
    sources_text, refs = build_sources(hits, template.sources_format, max(budget, 0))

    prompt: Prompt
    if template.family == "chat":
        prompt = ChatPrompt(
            (
                Message("system", _fill(template.sections["system"], question, sources_text)),
                *history,
                Message("user", _fill(template.sections["user"], question, sources_text)),
            )
        )
    else:
        prompt = CompletionPrompt(
            _fill(template.sections["prompt"], question, sources_text) + template.end
        )
    return BuiltPrompt(prompt, refs, template.key, template.stop, template.max_tokens)
