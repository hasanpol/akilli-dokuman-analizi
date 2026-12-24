"""Sohbette tablo sorusu (F16.3): soru → uygun tablolar → modelin planı → hesap.

Yalnız kapsamda sorgulanabilir tablo varsa devreye girer. Kapsamda başka belgeler de varsa
(ör. bütün kütüphane) modele ancak soru tablonun kendi sözcüklerini taşıyorsa sorulur; mevzuat
soruları böylece gecikmez ve yolu değişmez.
"""

import logging
import re
import threading
from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import Any

from app.llm.base import ChatPrompt, GenerationParams, LLMProvider, collect
from app.rag.generation.postprocess import normalize
from app.rag.query.followup import V2_RULE, is_followup
from app.rag.tables.data import TableInfo
from app.rag.tables.plan import Plan, PlanError, parse_plan, plan_grammar, plan_prompt
from app.services.ingestion import IngestionService

logger = logging.getLogger(__name__)

MAX_TABLES = 3
MAX_PLAN_TOKENS = 400
MAX_PREVIOUS = 3
_WORD = re.compile(r"\w+(?:-\w+)*")


@dataclass(frozen=True)
class Candidate:
    document_id: str
    filename: str
    info: TableInfo


@dataclass(frozen=True)
class TableResult:
    text: str
    source: dict[str, Any]
    plan: dict[str, Any]
    prompt: ChatPrompt


def _words(text: str) -> set[str]:
    """Karşılaştırma için sözcükler: ekler düşsün diye ilk 5 harf; kodlar ("lh-sl") bütün."""
    words = _WORD.findall(normalize(text))
    return {w if any(c.isdigit() or c == "-" for c in w) else w[:5] for w in words if len(w) > 1}


def mentions(question: str, info: TableInfo) -> bool:
    """Soru bu tablonun sözcüklerini taşıyor mu? Bir kod ya da en az iki sütun/değer sözcüğü."""
    words = _words(question)
    known = _words(" ".join([info.name, *(c.name for c in info.columns)]))
    codes: set[str] = set()
    for column in info.columns:
        values = _words(" ".join(column.categories))
        known |= values
        codes |= {v for v in values if any(ch.isdigit() for ch in v) or "-" in v}
        for example in column.examples:  # "M000001" → harf + aynı uzunlukta rakam
            shape = re.fullmatch(r"([a-zçğıöşü]+-?)(\d+)", normalize(example))
            if shape:
                pattern = re.compile(re.escape(shape[1]) + rf"\d{{{len(shape[2])}}}")
                codes |= {w for w in words if pattern.match(w)}
    # "Hat" gibi kısa adlar ek alınca da tanınsın ("hatta").
    short = tuple(k for k in known if 3 <= len(k) <= 4)
    hits = sum(w in known or w.startswith(short) for w in words)
    return bool(words & codes) or hits >= 2


class TableQuestions:
    def __init__(self, ingestion: IngestionService) -> None:
        self.ingestion = ingestion

    def candidates(self, scope: Sequence[str], question: str) -> list[Candidate]:
        found: list[Candidate] = []
        only_tables = True
        for document_id in scope:
            infos = self.ingestion.tables.infos(document_id)
            only_tables = only_tables and bool(infos)
            if infos:
                filename = self.ingestion.get(document_id).filename
                found += [Candidate(document_id, filename, info) for info in infos]
        if not only_tables:
            found = [c for c in found if mentions(question, c.info)]
        found = found[:MAX_TABLES]
        names = [c.info.name for c in found]
        # Aynı adlı sayfalar ("Sayfa1") dosya adıyla ayrılır.
        return [
            replace(c, info=replace(c.info, name=f"{c.filename} / {c.info.name}"))
            if names.count(c.info.name) > 1
            else c
            for c in found
        ]

    def answer(
        self,
        provider: LLMProvider,
        question: str,
        candidates: Sequence[Candidate],
        previous: Sequence[str] = (),
        cancel: threading.Event | None = None,
    ) -> TableResult | None:
        """Hesaplanan cevap; soru tabloyla hesaplanamıyorsa None (olağan arama sürer)."""
        infos = [c.info for c in candidates]
        earlier = list(previous)[-MAX_PREVIOUS:] if is_followup(question, V2_RULE) else []
        prompt = plan_prompt(question, infos, earlier)
        params = GenerationParams(max_tokens=MAX_PLAN_TOKENS, grammar=plan_grammar(infos))
        text, _ = collect(provider.stream(prompt, params, cancel))
        if cancel is not None and cancel.is_set():
            return None
        try:
            plan = parse_plan(text, infos)
        except PlanError as exc:
            logger.warning("Tablo planı kullanılamadı (%s): %s", exc, text[:300])
            return None
        if plan is None:
            return None
        chosen = next(c for c in candidates if c.info is plan.table)
        return self._run(chosen, plan, prompt)

    def _run(self, chosen: Candidate, plan: Plan, prompt: ChatPrompt) -> TableResult:
        answer = self.ingestion.tables.run(chosen.document_id, plan)
        source = {
            "n": 1,
            "document_id": chosen.document_id,
            "filename": chosen.filename,
            "page": plan.table.page,
            "chunk_id": "",
            "score": None,
            "text": f"“{plan.table.name}” tablosunun bütün satırları üzerinden hesaplandı "
            f"({answer.matched} satır koşula uyuyor).",
        }
        return TableResult(answer.text, source, plan.raw, prompt)
