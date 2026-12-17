"""İstem kurucu (F3.4): şablon + soru + kaynaklar + geçmiş → modele gidecek istem.

- chat ailesi: [sistem] + geçmiş (son soru-cevaplar) + [kullanıcı mesajı] (v1 ile aynı düzen).
  Şablonda `{{history}}` varsa (F14.3) geçmiş mesaj olarak değil, kullanıcının önceki sözleri
  listesi olarak kullanıcı mesajının içine yazılır: model kendi eski cevabına değil, kullanıcının
  verdiği bilgilere (ortalama, sınıf, tarih) dayanır.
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
from app.rag.query.glossary import term_notes
from app.rag.types import ScoredChunk

ANSWER_RESERVE_TOKENS = 512
MAX_HISTORY_CHARS = 400
MAX_LAST_ANSWER_CHARS = 600


@dataclass(frozen=True)
class BuiltPrompt:
    prompt: Prompt
    sources: list[SourceRef]
    template_key: str
    stop: tuple[str, ...]
    max_tokens: int | None
    grammar: str | None = None
    has_sections: bool = False

    def params(self, base: GenerationParams) -> GenerationParams:
        """Şablonun durdurma dizgileri ve token sınırı genel ayarların üstüne yazılır."""
        return GenerationParams(
            temperature=base.temperature,
            max_tokens=self.max_tokens if self.max_tokens is not None else base.max_tokens,
            stop=self.stop or base.stop,
            seed=base.seed,
            top_p=base.top_p,
            repeat_penalty=base.repeat_penalty,
            grammar=self.grammar,
        )


def _fill(text: str, question: str, sources: str, history: str = "") -> str:
    return (
        text.replace("{{sources}}", sources)
        .replace("{{history}}", history)
        .replace("{{question}}", question)
    )


def history_note(previous: Sequence[str], last_answer: str = "") -> str:
    """Kullanıcının bu sohbette daha önce yazdıkları (ve gerekiyorsa son cevap)."""
    if not previous:
        return ""
    lines = [f"- {' '.join(text.split())[:MAX_HISTORY_CHARS]}" for text in previous]
    note = "Kullanıcının bu sohbette daha önce yazdıkları:\n" + "\n".join(lines) + "\n\n"
    if last_answer:
        short = " ".join(last_answer.split())[:MAX_LAST_ANSWER_CHARS]
        note += f"Senin son cevabın: {short}\n\n"
    return note


def warmup_prompt(template: PromptTemplate) -> ChatPrompt | None:
    """İstemin her soruda aynı kalan başı (talimat + örnekler); önbelleğe almak için."""
    if template.family != "chat":
        return None
    return ChatPrompt((*_prefix(template, template.sections["system"]), Message("user", ".")))


def _prefix(template: PromptTemplate, system: str) -> list[Message]:
    messages = [Message("system", system)]
    for asked, answered in template.examples:
        messages += [Message("user", asked), Message("assistant", answered)]
    return messages


def build_prompt(
    template: PromptTemplate,
    question: str,
    hits: Sequence[ScoredChunk] = (),
    history: Sequence[Message] = (),
    num_ctx: int = 4096,
    previous: Sequence[str] = (),
    last_answer: str = "",
    warnings: Sequence[str] = (),
) -> BuiltPrompt:
    """`history`: mesaj olarak eklenen geçmiş. `previous` / `last_answer`: `{{history}}` yeri
    olan şablonlarda kullanıcının önceki sözleri ve (devam sorusunda) son cevap. `warnings`:
    modele soruyla birlikte iletilen uyarılar (yanlış hesap, uydurma alıntı, resmî belge
    isteği; F14.3, F14.5)."""
    as_note = "{{history}}" in template.sections.get("user", "")
    note = history_note(previous, last_answer) + term_notes(question) if as_note else ""
    if as_note and warnings:
        note += "".join(f"{warning}\n" for warning in warnings) + "\n"
    elif warnings and template.family == "chat":  # {{history}} yeri olmayan şablon (3B)
        question = "\n".join([question, "", *warnings])
    use_history = template.family == "chat" and not as_note
    fixed = "".join(template.sections.values()) + question + note
    fixed += "".join(asked + answered for asked, answered in template.examples)
    if use_history:
        fixed += "".join(m.content for m in history)
    reserve = max(ANSWER_RESERVE_TOKENS, template.max_tokens or 0)
    budget = num_ctx - reserve - estimate_tokens(fixed)
    sources_text, refs = build_sources(
        hits, template.sources_format, max(budget, 0), template.max_source_chars
    )

    prompt: Prompt
    if template.family == "chat":
        prompt = ChatPrompt(
            (
                *_prefix(template, _fill(template.sections["system"], question, sources_text)),
                *(history if use_history else ()),
                Message("user", _fill(template.sections["user"], question, sources_text, note)),
            )
        )
    else:
        prompt = CompletionPrompt(
            _fill(template.sections["prompt"], question, sources_text) + template.end
        )
    return BuiltPrompt(
        prompt,
        refs,
        template.key,
        template.stop,
        template.max_tokens,
        template.grammar,
        template.has_sections,
    )
