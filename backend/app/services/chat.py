"""Sohbet servisi (F3.6): bir sorunun uçtan uca yolculuğu (PLAN §4.7).

    soru → geçmiş penceresi → model hazır → (kapsam varsa) arama → istem → üretim → son işlem
         → mesaj ve sorgu kaydı

`ask()` bir olay akışı (generator) döner. API (F4) bu olayları SSE olarak gönderir:
    StatusEvent  ör. "BİLGE yükleniyor…", "Şartlar değerlendiriliyor…"
    MetaEvent    arama metni, kaynaklar, model, istem sürümü (cevaptan önce; arayüz kaynakları
                 hemen gösterebilsin)
    TokenOut     cevabın bir parçası
    DoneOut      mesaj id, durum, atıflar, ölçümler
    ErrorOut     kod + Türkçe mesaj (bu durumda DoneOut gelmez)
İptal: `cancel` olayı kurulursa ya da tüketici akışı kapatırsa (istemci bağlantıyı kesti)
üretim durur ve cevap "stopped" olarak kaydedilir.

Bölümlü şablonlarda (F14.3, `rag_chat@v4`) model önce dayandığı hükmü ve değerlendirmesini yazar;
bunlar kullanıcıya akıtılmaz, `metrics["basis"]` içinde saklanır ve arayüzde "Dayanak" başlığı
altında açılır. Akışta yalnız CEVAP bölümü görünür.
"""

import contextlib
import json
import logging
import queue
import threading
import time
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, replace
from typing import Any, Protocol

from app.core.config import Settings
from app.core.errors import AppError, ProviderError
from app.llm.base import (
    ChatPrompt,
    GenerationParams,
    LLMProvider,
    Message,
    Prompt,
    StreamEvent,
    TokenEvent,
    as_dicts,
)
from app.llm.manager import StatusCallback
from app.llm.registry import ModelSpec
from app.rag.generation import PostProcessed, postprocess
from app.rag.generation.arithmetic import corrections
from app.rag.generation.postprocess import NOT_FOUND_SENTENCE, without_loop
from app.rag.generation.quotes import CitationRewriter, check_quotes
from app.rag.generation.structured import Section, SectionSplitter, Text
from app.rag.prompting import BuiltPrompt, build_prompt, get_template
from app.rag.prompting.context import SourceRef
from app.rag.query.followup import V2_RULE, is_followup, search_texts
from app.rag.query.intent import (
    INSTRUCTIONS_REPLY,
    OFFICIAL_DOCUMENT_WARNING,
    is_instruction_attack,
    is_official_document_request,
    is_summary_request,
    without_outer_quotes,
)
from app.rag.retrieval.base import Retriever
from app.rag.retrieval.reranked import retrieve_merged
from app.rag.tables.plan import PLAN_VERSION
from app.rag.types import ScoredChunk
from app.services.analysis import (
    REPORT_TEMPLATE,
    AnalysisDone,
    AnalysisError,
    AnalysisService,
    AnalysisStatus,
    AnalysisToken,
)
from app.services.tables import TableQuestions, TableResult
from app.storage.repositories.conversations import ConversationRepository

logger = logging.getLogger(__name__)

# Sohbette "özetle" denince doküman analizine yönlendirilecek en çok doküman (F10.6). Daha
# fazlası için her dokümanın analizi dakikalar sürebilir; o zaman normal aramalı cevap verilir.
MAX_SUMMARY_DOCUMENTS = 3
LOOP_WINDOW = 1000  # yineleme, cevabın son bu kadar karakterinde aranır
MAX_PREVIOUS = 6  # isteme yazılan önceki kullanıcı sözü sayısı


SEARCH_STATUS = "Belgeler aranıyor…"
TABLE_STATUS = "Tablo hesaplanıyor…"
RULE_STATUS = "İlgili hükümler çıkarılıyor…"
REASONING_STATUS = "Şartlar değerlendiriliyor…"


# ---------------------------------------------------------------- olaylar
@dataclass(frozen=True)
class StatusEvent:
    message: str


@dataclass(frozen=True)
class MetaEvent:
    search_query: str
    sources: list[dict[str, Any]]
    model_id: str
    prompt_version: str


@dataclass(frozen=True)
class TokenOut:
    text: str


@dataclass(frozen=True)
class DoneOut:
    message_id: int
    status: str
    citations: list[int]
    invalid_citations: list[int]
    metrics: dict[str, Any]


@dataclass(frozen=True)
class ErrorOut:
    code: str
    message: str
    message_id: int | None = None


ChatEvent = StatusEvent | MetaEvent | TokenOut | DoneOut | ErrorOut


class ModelProvider(Protocol):
    """Servisin model yöneticisinden beklediği (testlerde sahtesi verilir)."""

    def spec(self, model_id: str) -> ModelSpec: ...

    def ensure_ready(
        self, model_id: str, on_status: StatusCallback | None = None
    ) -> LLMProvider: ...


@dataclass
class ChatRequest:
    conversation_id: str
    content: str
    model_id: str | None = None
    temperature: float | None = None
    scope: list[str] | None = None  # verilirse sohbetin kapsamı güncellenir
    seed: int | None = None
    # F10.5: "strict" kaynağa sadık (ölçülmüş varsayılan) · "analysis" kaynaklı cevap + yorum
    mode: str = "strict"


class _Timer:
    def __init__(self, clock: Callable[[], float]) -> None:
        self.clock = clock
        self.start = clock()

    def ms(self, since: float | None = None) -> float:
        return round((self.clock() - (self.start if since is None else since)) * 1000, 1)


@contextlib.contextmanager
def _open(stream: Iterator[StreamEvent]) -> Iterator[Iterator[StreamEvent]]:
    """Model akışı; yarıda bırakılsa da kapanır, sunucu boşuna üretmeyi sürdürmez."""
    try:
        yield stream
    finally:
        close = getattr(stream, "close", None)
        if close is not None:
            close()


def source_payload(ref: SourceRef) -> dict[str, Any]:
    chunk = ref.chunk
    return {
        "n": ref.number,
        "document_id": chunk.document_id,
        "filename": chunk.filename,
        "page": chunk.page,
        "chunk_id": chunk.chunk_id,
        "score": round(ref.score, 4),
        "text": chunk.text,
    }


def prompt_text(prompt: Prompt) -> str:
    """Sorgu kaydı için istemin düz hâli (mesaj listesi JSON olarak)."""
    if isinstance(prompt, ChatPrompt):
        return json.dumps(as_dicts(prompt.messages), ensure_ascii=False, indent=1)
    return prompt.text


class ChatService:
    def __init__(
        self,
        settings: Settings,
        conversations: ConversationRepository,
        retriever: Retriever,
        models: ModelProvider,
        index_version: Callable[[], str] = lambda: "",
        clock: Callable[[], float] = time.perf_counter,
        analysis: AnalysisService | None = None,
        tables: TableQuestions | None = None,
    ) -> None:
        self.analysis = analysis
        self.tables = tables
        self.settings = settings
        self.conversations = conversations
        self.retriever = retriever
        self.models = models
        self.index_version = index_version
        self.clock = clock

    # ------------------------------------------------------------ yardımcılar
    def _template_key(self, spec: ModelSpec, rag: bool, mode: str = "strict") -> str:
        s = self.settings
        family = spec.family
        if rag and family == "chat" and mode == "analysis":
            return s.prompt_analysis
        if rag:
            return s.prompt_chat_for(spec.id) if family == "chat" else s.prompt_base
        return s.prompt_general_chat if family == "chat" else s.prompt_general_base

    def _num_ctx(self, spec: ModelSpec) -> int:
        return (
            self.settings.llama_server_ctx if spec.provider == "llamacpp" else self.settings.num_ctx
        )

    def _ready(self, model_id: str) -> Iterator[StatusEvent | LLMProvider]:
        """Modeli hazırlarken gelen durum mesajlarını anında akışa verir, en son sağlayıcıyı.

        `ensure_ready` BİLGE için saniyelerce bekler; bekleme ayrı iş parçacığında yapılır ki
        "BİLGE yükleniyor…" mesajı yükleme bitmeden arayüze ulaşsın.
        """
        updates: queue.Queue[tuple[str, Any]] = queue.Queue()

        def work() -> None:
            try:
                provider = self.models.ensure_ready(
                    model_id, lambda message: updates.put(("status", message))
                )
                updates.put(("ready", provider))
            except BaseException as exc:  # noqa: BLE001 — ana akışa taşınır
                updates.put(("error", exc))

        threading.Thread(target=work, name="model-ready", daemon=True).start()
        while True:
            kind, value = updates.get()
            if kind == "status":
                yield StatusEvent(value)
            elif kind == "ready":
                yield value
                return
            else:
                raise value

    # ------------------------------------------------------------ ana akış
    def ask(
        self, request: ChatRequest, cancel: threading.Event | None = None
    ) -> Iterator[ChatEvent]:
        timer = _Timer(self.clock)
        cancel = cancel or threading.Event()
        request = replace(request, content=without_outer_quotes(request.content))
        conversation = self.conversations.get(request.conversation_id)
        if request.scope is not None:
            conversation = self.conversations.update(conversation.id, scope=request.scope)
        model_id = request.model_id or conversation.model_id or self.settings.default_model
        spec = self.models.spec(model_id)
        if conversation.model_id != model_id:
            self.conversations.update(conversation.id, model_id=model_id)

        history_pairs = self.conversations.history(conversation.id, self.settings.history_turns)
        previous = self.conversations.user_questions(conversation.id)
        self.conversations.add_message(conversation.id, "user", request.content)

        # 1) Arama (kapsam boşsa genel sohbet: arama yok)
        rag = bool(conversation.scope)
        if (
            rag
            and self.analysis is not None
            and spec.family == "chat"
            and len(conversation.scope) <= MAX_SUMMARY_DOCUMENTS
            and is_summary_request(request.content)
        ):
            # "Bu dokümanı özetle" gibi bütün dokümanı isteyen soruya birkaç parçalık arama
            # yetmez: doküman analizi (map-reduce, önbellekli) cevap olur (F10.6, K-33).
            yield from self._summarize(request, conversation.id, conversation.scope, spec, cancel)
            return
        queries = (
            search_texts(self.settings.followup_rule, previous, request.content) if rag else [""]
        )
        search_query = queries[0]
        hits: list[ScoredChunk] = []
        retrieval_ms = 0.0
        state = _Answer(self, request, conversation.id, spec)
        state.search_query = search_query
        if is_instruction_attack(request.content):
            state.parts.append(INSTRUCTIONS_REPLY)
            yield MetaEvent("", [], spec.id, "")
            yield TokenOut(INSTRUCTIONS_REPLY)
            message_id, result = state.save(retrieval_ms=0.0, total_ms=timer.ms())
            yield DoneOut(message_id, result.status, [], [], state.metrics)
            return
        try:
            # Model aramadan önce hazırlanır: yeniden sıralayıcı sunucusu da onunla açılır (F14.2).
            provider: LLMProvider | None = None
            for item in self._ready(spec.id):
                if isinstance(item, StatusEvent):
                    yield item
                else:
                    provider = item
            assert provider is not None
            # Sayma, ortalama, oran gibi tablo soruları: hesabı veritabanı yapar (F16.3, K-52).
            candidates = (
                self.tables.candidates(conversation.scope, request.content)
                if self.tables is not None and rag and spec.family == "chat"
                else []
            )
            if self.tables is not None and candidates:
                yield StatusEvent(TABLE_STATUS)
                table = self.tables.answer(provider, request.content, candidates, previous, cancel)
                if table is not None:
                    yield from self._table_answer(state, table, timer)
                    return
            if rag:
                yield StatusEvent(SEARCH_STATUS)
                started = self.clock()
                hits = retrieve_merged(
                    self.retriever,
                    queries,
                    self.settings.top_k_for(spec.id),
                    conversation.scope,
                )
                retrieval_ms = timer.ms(started)

            # 2) İstem
            template = get_template(self._template_key(spec, rag, request.mode))
            history = build_history(history_pairs)
            follows = bool(history_pairs) and is_followup(request.content, V2_RULE)

            # Sahte "resmî onay yazısı" isteği: baştan uyarılır (yeniden yazdırmada da kalır).
            official = is_official_document_request(request.content)
            standing = [OFFICIAL_DOCUMENT_WARNING] if official else []

            def build(warnings: Sequence[str] = ()) -> BuiltPrompt:
                return build_prompt(
                    template,
                    request.content,
                    hits,
                    history,
                    self._num_ctx(spec),
                    previous=previous[-MAX_PREVIOUS:],
                    last_answer=history_pairs[-1][1] if follows else "",
                    warnings=[*standing, *warnings],
                )

            state.built = built = build()
            yield MetaEvent(
                search_query,
                [source_payload(r) for r in built.sources],
                spec.id,
                built.template_key,
            )

            # 3) Üretim
            params = built.params(
                GenerationParams(
                    temperature=(
                        request.temperature
                        if request.temperature is not None
                        else self.settings.temperature
                    ),
                    max_tokens=self.settings.answer_max_tokens,
                    seed=request.seed,
                )
            )
            state.params = params
            generation_started = self.clock()
            while True:
                if built.has_sections:
                    state.splitter = SectionSplitter()
                    yield StatusEvent(RULE_STATUS)
                with _open(provider.stream(built.prompt, params, cancel)) as stream:
                    for event in stream:
                        if isinstance(event, TokenEvent):
                            for out in state.receive(event.text):
                                if isinstance(out, TokenOut) and state.ttft_ms is None:
                                    state.ttft_ms = timer.ms()
                                yield out
                            if state.warnings or state.unsupported or state.looping():
                                break
                        else:
                            state.usage = event.usage
                if not state.warnings:
                    break
                # Hesap yanlış ya da alıntı uydurma: cevap gösterilmeden, uyarıyla bir kez daha.
                logger.info("Cevap yeniden yazdırılıyor: %s", state.warnings)
                state.built = built = build(state.take_warnings())
            for out in () if state.unsupported else state.finish():
                yield out
            state.generation_ms = timer.ms(generation_started)
        except GeneratorExit:
            # Tüketici akışı kapattı (istemci bağlantıyı kesti): yarım cevap "stopped" kaydedilir.
            cancel.set()
            state.save(stopped=True, retrieval_ms=retrieval_ms, total_ms=timer.ms())
            raise
        except AppError as exc:
            message_id, _ = state.save(
                failed=True, retrieval_ms=retrieval_ms, total_ms=timer.ms(), error=exc
            )
            yield ErrorOut(exc.code, exc.user_message, message_id)
            return
        except Exception as exc:  # beklenmeyen: teknik ayrıntı günlüğe, kullanıcıya genel mesaj
            logger.exception("Sohbet akışında beklenmeyen hata")
            wrapped = ProviderError(detail=f"{type(exc).__name__}: {exc}")
            message_id, _ = state.save(
                failed=True, retrieval_ms=retrieval_ms, total_ms=timer.ms(), error=wrapped
            )
            yield ErrorOut(wrapped.code, wrapped.user_message, message_id)
            return

        stopped = cancel.is_set() or state.usage_stop_reason() == "cancelled"
        message_id, result = state.save(
            stopped=stopped, retrieval_ms=retrieval_ms, total_ms=timer.ms()
        )
        yield DoneOut(
            message_id, result.status, result.citations, result.invalid_citations, state.metrics
        )

    def _table_answer(
        self,
        state: "_Answer",
        table: TableResult,
        timer: "_Timer",
    ) -> Iterator[ChatEvent]:
        """Veritabanının hesapladığı cevabı kaydeder ve gösterir (F16.3)."""
        request, spec = state.request, state.spec
        metrics: dict[str, Any] = {
            "total_ms": timer.ms(),
            "table_plan": table.plan,
            "index_version": self.index_version(),
        }
        # `saved_id`: istemci bu sırada bağlantıyı keserse cevap ikinci kez kaydedilmez.
        message_id = state.saved_id = self.conversations.add_message(
            state.conversation_id,
            "assistant",
            table.text,
            status="answered",
            model_id=spec.id,
            prompt_version=PLAN_VERSION,
            search_query="",
            sources=[table.source],
            metrics=metrics,
        )
        self.conversations.add_query_log(
            message_id,
            context="",
            prompt=prompt_text(table.prompt),
            settings={
                "model_id": spec.id,
                "model_source": spec.source,
                "prompt_version": PLAN_VERSION,
                "question": request.content,
                "route": "table",
                "mode": request.mode,
            },
            metrics=metrics,
        )
        yield MetaEvent("", [table.source], spec.id, PLAN_VERSION)
        yield TokenOut(table.text)
        yield DoneOut(message_id, "answered", [1], [], metrics)

    def _summarize(
        self,
        request: ChatRequest,
        conversation_id: str,
        scope: Sequence[str],
        spec: ModelSpec,
        cancel: threading.Event,
    ) -> Iterator[ChatEvent]:
        """Kapsamdaki dokümanların analiz raporlarını cevap olarak akıtır ve kaydeder."""
        assert self.analysis is not None
        timer = _Timer(self.clock)
        sources: list[dict[str, Any]] = [
            {
                "n": i,
                "document_id": document_id,
                "filename": self.analysis.filename(document_id),
                "page": 1,
                "chunk_id": "",
                "score": None,
                "text": "Dokümanın tamamı okundu (doküman analizi).",
            }
            for i, document_id in enumerate(scope, start=1)
        ]
        yield MetaEvent("", sources, spec.id, REPORT_TEMPLATE)
        parts: list[str] = []
        error: tuple[str, str] | None = None
        cached = 0

        def emit(text: str) -> TokenOut:
            parts.append(text)
            return TokenOut(text)

        try:
            for source in sources:
                if len(sources) > 1:
                    yield emit(("\n\n" if parts else "") + f"# {source['filename']}\n\n")
                document_id = str(source["document_id"])
                for event in self.analysis.analyze(document_id, spec.id, cancel=cancel):
                    if isinstance(event, AnalysisStatus):
                        yield StatusEvent(event.message)
                    elif isinstance(event, AnalysisToken):
                        yield emit(event.text)
                    elif isinstance(event, AnalysisDone):
                        if event.cached:
                            cached += 1
                            yield emit(event.analysis.content)
                    elif isinstance(event, AnalysisError):
                        error = (event.code, event.message)
                if error is not None or cancel.is_set():
                    break
        except GeneratorExit:
            cancel.set()
            self._store_summary(request, conversation_id, spec, sources, parts, "stopped", timer)
            raise
        if error is not None:
            message_id = self._store_summary(
                request, conversation_id, spec, sources, parts, "error", timer, error[0]
            )
            yield ErrorOut(error[0], error[1], message_id)
            return
        status = "stopped" if cancel.is_set() else "answered"
        message_id = self._store_summary(
            request, conversation_id, spec, sources, parts, status, timer, cached=cached
        )
        yield DoneOut(message_id, status, [], [], {"total_ms": timer.ms(), "summary": True})

    def _store_summary(
        self,
        request: ChatRequest,
        conversation_id: str,
        spec: ModelSpec,
        sources: list[dict[str, Any]],
        parts: list[str],
        status: str,
        timer: "_Timer",
        error_code: str | None = None,
        cached: int = 0,
    ) -> int:
        metrics: dict[str, Any] = {
            "total_ms": timer.ms(),
            "summary": True,
            "cached_analyses": cached,
            "index_version": self.index_version(),
        }
        if error_code is not None:
            metrics["error_code"] = error_code
        message_id = self.conversations.add_message(
            conversation_id,
            "assistant",
            "".join(parts).strip(),
            status=status,
            model_id=spec.id,
            prompt_version=REPORT_TEMPLATE,
            search_query="",
            sources=sources,
            metrics=metrics,
        )
        self.conversations.add_query_log(
            message_id,
            context="",
            prompt="",
            settings={
                "model_id": spec.id,
                "model_source": spec.source,
                "prompt_version": REPORT_TEMPLATE,
                "question": request.content,
                "route": "document_analysis",
                "documents": [s["document_id"] for s in sources],
                "mode": request.mode,
            },
            metrics=metrics,
        )
        return message_id


class _Answer:
    """Bir cevabın üretim sırasında biriken durumu ve kaydı (hata/iptal yolları da kaydeder)."""

    def __init__(
        self, service: ChatService, request: ChatRequest, conversation_id: str, spec: ModelSpec
    ) -> None:
        self.service = service
        self.request = request
        self.conversation_id = conversation_id
        self.spec = spec
        self.built: BuiltPrompt | None = None
        self.search_query = ""
        self.params: GenerationParams | None = None
        self.parts: list[str] = []
        self.splitter: SectionSplitter | None = None  # yalnız bölümlü şablonda
        self.usage: Any = None
        self.ttft_ms: float | None = None
        self.generation_ms: float | None = None
        self.metrics: dict[str, Any] = {}
        self.warnings: list[str] = []  # modele iletilecek uyarılar (hesap, uydurma alıntı)
        self.retried = False  # cevap en çok bir kez yeniden yazdırılır
        self.unsupported = False  # ikinci denemenin de bütün alıntıları uydurma
        self.corrected_sums: list[str] = []
        self.invented_quotes: list[str] = []
        self.basis: dict[str, str] = {}
        self.citations = CitationRewriter({})
        self.saved_id: int | None = None

    def receive(self, token: str) -> Iterator[StatusEvent | TokenOut]:
        """Modelden gelen parçayı kullanıcıya gösterilecek olaylara çevirir."""
        if self.splitter is None:
            self.parts.append(token)
            yield TokenOut(token)
            return
        yield from self._shown(self.splitter.feed(token))

    def finish(self) -> Iterator[StatusEvent | TokenOut]:
        if self.splitter is not None:
            yield from self._shown(self.splitter.finish())
            if rest := self.citations.finish():
                self.parts.append(rest)
                yield TokenOut(rest)

    def _shown(self, items: Iterator[Section | Text]) -> Iterator[StatusEvent | TokenOut]:
        for item in items:
            if isinstance(item, Text):
                if text := self.citations.feed(item.text):
                    self.parts.append(text)
                    yield TokenOut(text)
            elif item.name == "reasoning":
                yield StatusEvent(REASONING_STATUS)
            elif item.name == "answer" and self.splitter is not None:
                self._check_basis(self.splitter.basis)
                if self.unsupported:
                    self.parts.append(NOT_FOUND_SENTENCE)
                    yield TokenOut(NOT_FOUND_SENTENCE)
                if self.warnings or self.unsupported:
                    return  # modelin cevabı gösterilmez

    def _check_basis(self, basis: dict[str, str]) -> None:
        """Cevap başlamadan alıntıları ve hesapları denetler (`quotes.py`, `arithmetic.py`)."""
        if not basis:
            return
        sources = {r.number: r.chunk.text for r in self.built.sources} if self.built else {}
        quotes = check_quotes(basis["rule"], sources)
        self.citations = CitationRewriter(quotes.renumber)
        reasoning = self.citations.feed(basis["reasoning"]) + self.citations.finish()
        self.basis = {"rule": quotes.rule, "reasoning": reasoning}
        if self.retried:
            # İki denemede de yalnız uydurma alıntı: cevabın dayanağı yok, modele bırakılmaz.
            self.unsupported = quotes.all_invented
            if self.unsupported:
                self.basis = {}
            return
        self.corrected_sums = corrections(basis["reasoning"])
        self.invented_quotes = quotes.invented
        if self.corrected_sums:
            sums = "; ".join(self.corrected_sums)
            self.warnings.append(f"Doğru hesap (bu sonuçları kullan): {sums}")
        if self.invented_quotes:
            # Uydurma cümle uyarıda yinelenirse model onu yeniden yazıyor; yalnız kelimeler verilir.
            words = ", ".join(f"“{w}”" for w in quotes.unknown)
            absent = f"Kaynaklarda {words} hiç geçmiyor. " if words else ""
            self.warnings.append(
                f"Uyarı: {absent}Yalnız kaynaklarda aynen yazan cümleleri al; sorulan şey "
                f"kaynaklarda yoksa CEVAP'a yalnız “{NOT_FOUND_SENTENCE}” yaz."
            )

    def take_warnings(self) -> list[str]:
        """Uyarıları verir; yeniden yazılacak cevap için önceki denemeyi siler."""
        warnings, self.warnings, self.retried = self.warnings, [], True
        self.basis, self.citations = {}, CitationRewriter({})
        return warnings

    def looping(self) -> bool:
        """Model aynı sözü yineleyip duruyorsa fazlasını siler; üretim durdurulmalıdır."""
        text = "".join(self.parts)
        shorter = without_loop(text[-LOOP_WINDOW:])
        if len(shorter) == len(text[-LOOP_WINDOW:]):
            return False
        logger.warning("Cevapta döngü bulundu, üretim durduruldu")
        self.parts = [text[:-LOOP_WINDOW] + shorter]
        return True

    def usage_stop_reason(self) -> str:
        return str(getattr(self.usage, "stop_reason", "") or "")

    def _metrics(self, retrieval_ms: float, total_ms: float) -> dict[str, Any]:
        usage = self.usage
        return {
            "retrieval_ms": retrieval_ms,
            "ttft_ms": self.ttft_ms,  # soru gönderilinceden ilk token'a (kullanıcının beklediği)
            "llm_ttft_ms": getattr(usage, "ttft_ms", None),  # yalnız modelin ilk token süresi
            "generation_ms": self.generation_ms,
            "total_ms": total_ms,
            "prompt_tokens": getattr(usage, "prompt_tokens", None),
            "completion_tokens": getattr(usage, "completion_tokens", None),
            "stop_reason": self.usage_stop_reason(),
            "index_version": self.service.index_version(),
        }

    def save(
        self,
        *,
        stopped: bool = False,
        failed: bool = False,
        retrieval_ms: float,
        total_ms: float,
        error: AppError | None = None,
    ) -> tuple[int, PostProcessed]:
        """Cevabı son işlemden geçirip mesaj + sorgu kaydı olarak yazar (bir kez)."""
        sources = self.built.sources if self.built else []
        result = postprocess("".join(self.parts), len(sources), stopped=stopped, failed=failed)
        return self._store(result.status, result.text, retrieval_ms, total_ms, error), result

    def _store(
        self,
        status: str,
        text: str,
        retrieval_ms: float,
        total_ms: float,
        error: AppError | None,
    ) -> int:
        if self.saved_id is not None:
            return self.saved_id
        repo = self.service.conversations
        self.metrics = self._metrics(retrieval_ms, total_ms)
        if error is not None:
            self.metrics["error_code"] = error.code
        if self.basis:
            self.metrics["basis"] = self.basis
        if self.corrected_sums:
            self.metrics["corrected_sums"] = self.corrected_sums
        if self.invented_quotes:
            self.metrics["invented_quotes"] = self.invented_quotes
        built = self.built
        sources = [source_payload(r) for r in built.sources] if built else []
        self.saved_id = repo.add_message(
            self.conversation_id,
            "assistant",
            text,
            status=status,
            model_id=self.spec.id,
            prompt_version=built.template_key if built else "",
            search_query=self.search_query,
            sources=sources,
            metrics=self.metrics,
        )
        settings = self.service.settings
        params = self.params
        repo.add_query_log(
            self.saved_id,
            context="\n\n".join(
                f"[{s['n']}] {s['filename']} · sayfa {s['page']}\n{s['text']}" for s in sources
            ),
            prompt=prompt_text(built.prompt) if built else "",
            settings={
                "model_id": self.spec.id,
                "model_source": self.spec.source,
                "prompt_version": built.template_key if built else "",
                "question": self.request.content,
                "search_query": self.search_query,
                "retriever": self.service.retriever.name,
                "top_k": settings.top_k_for(self.spec.id),
                "followup_rule": settings.followup_rule,
                "mode": self.request.mode,
                "temperature": params.temperature if params else None,
                "max_tokens": params.max_tokens if params else None,
                "seed": params.seed if params else None,
                "error": error.to_dict() if error else None,
            },
            metrics=self.metrics,
        )
        return self.saved_id


def build_history(pairs: Sequence[tuple[str, str]]) -> list[Message]:
    return [m for q, a in pairs for m in (Message("user", q), Message("assistant", a))]
