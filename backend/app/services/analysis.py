"""Doküman analizi servisi (F10.6, PLAN K-33): bütün dokümanı okuyup sayfa atıflı rapor yazar.

Neden ayrı bir yol? Sohbetteki arama en alakalı 4 parçayı getirir; "bu dokümanı özetle" gibi
bütüne dair bir soru 4 parçayla cevaplanamaz. Analiz bütün sayfaları okur:

  1. Sayfalar, model bağlamına (num_ctx, varsayılan 8192 token) sığacak bölümlere ayrılır;
     her sayfanın başına "[Sayfa N]" yazılır. Kısa doküman tek bölümdür ve doğrudan 3. adıma geçer.
  2. Her bölümden önemli bilgiler sayfa atıflı kısa maddeler olarak çıkarılır
     (`doc_notes@v2`, F11.4; ayar `analysis_notes_template`).
     Notlar da bağlama sığmazsa notlar aynı yolla bir tur daha yoğunlaştırılır.
  3. Notlardan rapor yazılır (`doc_report@v1`): Özet · Ana konular · Önemli bilgiler ·
     Değerlendirme. Rapor yazılırken token token akar (arayüz canlı gösterir).
  4. Rapor saklanır (doküman + model başına). Aynı istek bir dahaki sefere anında döner.

Model: sohbet ailesinden (ministral). BİLGE (Base) talimat izleyemediği için analizde
varsayılan sohbet modeli kullanılır. Ollama'da `num_ctx` değiştirmek modeli yeniden yükletir;
bu yüzden analiz de sohbetle aynı bağlam boyunu kullanır.
"""

import logging
import re
import threading
import time
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from typing import Protocol

from app.core.config import Settings
from app.core.errors import AppError, ProviderError
from app.llm.base import ChatPrompt, GenerationParams, LLMProvider, Message, TokenEvent
from app.llm.manager import StatusCallback
from app.llm.registry import ModelSpec
from app.rag.prompting import get_template
from app.rag.prompting.context import CHARS_PER_TOKEN, estimate_tokens
from app.rag.prompting.templates import PromptTemplate
from app.rag.types import Page
from app.services.ingestion import IngestionService
from app.storage.repositories.analyses import AnalysisInfo, AnalysisRepository

logger = logging.getLogger(__name__)

REPORT_TEMPLATE = "doc_report@v1"
MAX_CONDENSE_ROUNDS = 3
MAX_REMEMBERED_NOTES = 2000  # bellekteki bölüm notu sınırı (~birkaç MB)


class ModelProvider(Protocol):
    """Servisin model yöneticisinden beklediği (chat.ModelProvider ile aynı; testte sahtesi)."""

    def spec(self, model_id: str) -> ModelSpec: ...

    def ensure_ready(
        self, model_id: str, on_status: StatusCallback | None = None
    ) -> LLMProvider: ...


# ---------------------------------------------------------------- olaylar
@dataclass(frozen=True)
class AnalysisStatus:
    message: str
    ratio: float  # 0..1 ilerleme


@dataclass(frozen=True)
class AnalysisToken:
    text: str


@dataclass(frozen=True)
class AnalysisDone:
    analysis: AnalysisInfo
    cached: bool


@dataclass(frozen=True)
class AnalysisError:
    code: str
    message: str


AnalysisEvent = AnalysisStatus | AnalysisToken | AnalysisDone | AnalysisError


@dataclass(frozen=True)
class Section:
    first_page: int
    last_page: int
    text: str


# ---------------------------------------------------------------- yardımcılar
def content_budget(template: PromptTemplate, num_ctx: int) -> int:
    """Şablona konabilecek içerik (karakter): bağlam − cevap payı − şablonun kendisi."""
    fixed = estimate_tokens("".join(template.sections.values()))
    tokens = num_ctx - (template.max_tokens or 512) - fixed - 64  # 64: başlık ve pay
    return max(int(tokens * CHARS_PER_TOKEN), 1000)


def labeled(page: Page) -> str:
    return f"[Sayfa {page.number}]\n{page.text.strip()}"


def split_sections(pages: Sequence[Page], budget: int) -> list[Section]:
    """Ardışık sayfaları bütçeyi aşmayacak bölümlere toplar. Tek başına bütçeyi aşan sayfa
    kendi içinde parçalara bölünür (her parça aynı sayfa işaretini taşır)."""
    sections: list[Section] = []
    current: list[str] = []
    first = last = 0
    size = 0

    def flush() -> None:
        nonlocal current, size
        if current:
            sections.append(Section(first, last, "\n\n".join(current)))
        current, size = [], 0

    for page in pages:
        if not page.text.strip():
            continue
        block = labeled(page)
        if len(block) > budget:
            flush()
            body = page.text.strip()
            step = budget - 20
            for start in range(0, len(body), step):
                piece = f"[Sayfa {page.number}]\n{body[start : start + step]}"
                sections.append(Section(page.number, page.number, piece))
            continue
        if size + len(block) + 2 > budget:
            flush()
        if not current:
            first = page.number
        current.append(block)
        last = page.number
        size += len(block) + 2
    flush()
    return sections


_BULLET = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+")


def clean_notes(text: str) -> str:
    """Model çıktısından yalnız madde satırlarını alır ("- ... (s. N)")."""
    lines = []
    for line in text.splitlines():
        if _BULLET.match(line):
            lines.append("- " + _BULLET.sub("", line).strip())
    return "\n".join(lines) if lines else text.strip()


def fill(template: PromptTemplate, header: str, content: str) -> ChatPrompt:
    def put(text: str) -> str:
        return text.replace("{{question}}", header).replace("{{sources}}", content)

    return ChatPrompt(
        (
            Message("system", put(template.sections["system"])),
            Message("user", put(template.sections["user"])),
        )
    )


# ---------------------------------------------------------------- servis
class AnalysisService:
    def __init__(
        self,
        settings: Settings,
        ingestion: IngestionService,
        analyses: AnalysisRepository,
        models: ModelProvider,
        clock: Callable[[], float] = time.perf_counter,
    ) -> None:
        self.settings = settings
        self.ingestion = ingestion
        self.analyses = analyses
        self.models = models
        self.clock = clock
        # F11.5: bölüm notları bellekte saklanır (doküman, model, şablon, bölüm metni → not).
        # Önden analiz kullanıcı işi yüzünden yarıda kalırsa ya da kullanıcı aynı dokümanın
        # analizini açarsa biten bölümler yeniden üretilmez. Sıcaklık 0: not aynı çıkardı.
        self._notes: dict[tuple[str, str, str, str], str] = {}
        self._notes_lock = threading.Lock()

    def model_for(self, model_id: str | None) -> str:
        """Analizde kullanılacak model: istenen sohbet modeli, değilse varsayılan."""
        chosen = model_id or self.settings.default_model
        if self.models.spec(chosen).family != "chat":
            return self.settings.default_model
        return chosen

    def filename(self, document_id: str) -> str:
        return self.ingestion.get(document_id).filename

    def get(self, document_id: str) -> AnalysisInfo | None:
        self.ingestion.get(document_id)  # doküman yoksa DOCUMENT_NOT_FOUND
        return self.analyses.get(document_id)

    def analyze(
        self,
        document_id: str,
        model_id: str | None = None,
        force: bool = False,
        cancel: threading.Event | None = None,
    ) -> Iterator[AnalysisEvent]:
        cancel = cancel or threading.Event()
        info = self.ingestion.get(document_id)
        model = self.model_for(model_id)
        if not force:
            # Önce istenen modelin raporu; yoksa başka bir sohbet modeliyle (ör. önden analiz,
            # F11.5) yazılmış rapor. Kullanıcı isterse "Yeniden oluştur" ile kendi modelini seçer.
            cached = self.analyses.get(document_id, model) or self.analyses.get(document_id)
            if cached is not None:
                yield AnalysisDone(cached, cached=True)
                return
        started = self.clock()
        try:
            yield AnalysisStatus("Model hazırlanıyor", 0.0)
            provider = self.models.ensure_ready(model)
            # Büyük tablonun önizleme satırları okunmaz, sütun özeti okunur (F16.2).
            pages = [p for p in self.ingestion.get_pages(document_id) if p.searchable]
            notes_template = get_template(self.settings.analysis_notes_template)
            report_template = get_template(REPORT_TEMPLATE)
            num_ctx = self.settings.num_ctx
            report_budget = content_budget(report_template, num_ctx)
            total = sum(len(labeled(p)) + 2 for p in pages if p.text.strip())
            sections: list[Section] = []
            if total <= report_budget:
                content = "\n\n".join(labeled(p) for p in pages if p.text.strip())
            else:
                sections = split_sections(pages, content_budget(notes_template, num_ctx))
                notes: list[str] = []
                for i, section in enumerate(sections, start=1):
                    span = (
                        f"{section.first_page}"
                        if section.first_page == section.last_page
                        else f"{section.first_page}–{section.last_page}"
                    )
                    yield AnalysisStatus(
                        f"Sayfa {span} okunuyor ({i} / {len(sections)})",
                        0.85 * (i - 1) / len(sections),
                    )
                    header = f"'{info.filename}' dokümanının {span}. sayfaları"
                    key = (document_id, model, notes_template.key, section.text)
                    with self._notes_lock:
                        remembered = None if force else self._notes.get(key)
                    if remembered is None:
                        text = self._complete(
                            provider, notes_template, header, section.text, cancel
                        )
                        if cancel.is_set():
                            return
                        remembered = clean_notes(text)
                        with self._notes_lock:
                            if len(self._notes) >= MAX_REMEMBERED_NOTES:
                                self._notes.clear()
                            self._notes[key] = remembered
                    notes.append(remembered)
                content = "\n".join(n for n in notes if n)
                for _round in range(MAX_CONDENSE_ROUNDS):
                    if len(content) <= report_budget:
                        break
                    yield AnalysisStatus("Notlar birleştiriliyor", 0.87)
                    content = self._condense(
                        provider,
                        notes_template,
                        info.filename,
                        content,
                        content_budget(notes_template, num_ctx),
                        cancel,
                    )
                    if cancel.is_set():
                        return
                content = content[:report_budget]

            yield AnalysisStatus("Rapor yazılıyor", 0.9)
            parts: list[str] = []
            params = GenerationParams(temperature=0.0, max_tokens=report_template.max_tokens)
            prompt = fill(report_template, f"'{info.filename}' dokümanının", content)
            stop_reason = ""
            for event in provider.stream(prompt, params, cancel):
                if isinstance(event, TokenEvent):
                    parts.append(event.text)
                    yield AnalysisToken(event.text)
                else:
                    stop_reason = str(getattr(event.usage, "stop_reason", "") or "")
            if cancel.is_set():
                return
            report = "".join(parts).strip()
            if not report:
                raise ProviderError(detail="boş analiz raporu")
            if stop_reason == "length":  # sessizce kesilmiş rapor bırakma
                tail = "\n\n*(Rapor uzunluk sınırına ulaştığı için burada kesildi.)*"
                report += tail
                yield AnalysisToken(tail)
            metrics = {
                "duration_ms": round((self.clock() - started) * 1000),
                "pages": len(pages),
                "sections": len(sections) or 1,
                "content_chars": len(content),
                "truncated": stop_reason == "length",
            }
            saved = self.analyses.save(document_id, model, report, REPORT_TEMPLATE, metrics)
            logger.info(
                "Analiz: %s, %d sayfa, %d bölüm, %.1f sn",
                info.filename,
                len(pages),
                metrics["sections"],
                metrics["duration_ms"] / 1000,
            )
            yield AnalysisDone(saved, cached=False)
        except AppError as exc:
            yield AnalysisError(exc.code, exc.user_message)
        except Exception as exc:  # beklenmeyen: ayrıntı günlüğe
            logger.exception("Analiz beklenmeyen hatayla bitti: %s", document_id)
            wrapped = ProviderError(detail=f"{type(exc).__name__}: {exc}")
            yield AnalysisError(wrapped.code, wrapped.user_message)

    # ------------------------------------------------------------ model çağrıları
    def _complete(
        self,
        provider: LLMProvider,
        template: PromptTemplate,
        header: str,
        content: str,
        cancel: threading.Event,
    ) -> str:
        params = GenerationParams(temperature=0.0, max_tokens=template.max_tokens)
        parts = [
            event.text
            for event in provider.stream(fill(template, header, content), params, cancel)
            if isinstance(event, TokenEvent)
        ]
        return "".join(parts)

    def _condense(
        self,
        provider: LLMProvider,
        template: PromptTemplate,
        filename: str,
        notes: str,
        budget: int,
        cancel: threading.Event,
    ) -> str:
        """Notları bütçelik gruplar hâlinde yeniden maddeler (sayfa atıfları korunur)."""
        groups: list[list[str]] = [[]]
        size = 0
        for line in notes.splitlines():
            if size + len(line) + 1 > budget and groups[-1]:
                groups.append([])
                size = 0
            groups[-1].append(line)
            size += len(line) + 1
        out = []
        for group in groups:
            header = f"'{filename}' dokümanından çıkarılmış notlar"
            out.append(
                clean_notes(self._complete(provider, template, header, "\n".join(group), cancel))
            )
            if cancel.is_set():
                break
        return "\n".join(out)
