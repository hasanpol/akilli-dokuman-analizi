"""F10.6: doküman analizi servisi (map-reduce, önbellek) ve sohbetteki özet yönlendirmesi.

Gerçek parçalar: SQLite, Chroma, sayfa metinleri, istem şablonları. Sahte parça: model.
"""

import threading
from collections.abc import Callable

import pytest
from test_chat_service import FakeModels, FakeProvider, Library, make_chat

from app.core.config import Settings
from app.core.errors import ProviderError
from app.llm.base import ChatPrompt, DoneEvent, TokenEvent, Usage
from app.rag.types import Page
from app.services.analysis import (
    REPORT_TEMPLATE,
    AnalysisDone,
    AnalysisError,
    AnalysisService,
    AnalysisStatus,
    AnalysisToken,
    clean_notes,
    split_sections,
)
from app.services.chat import ChatRequest, ChatService, DoneOut, MetaEvent, StatusEvent, TokenOut
from app.services.ingestion import IngestionService
from app.storage.db import create_db_engine, make_session_factory
from app.storage.repositories.analyses import AnalysisRepository
from app.storage.repositories.conversations import ConversationRepository

REPORT = ["## Özet\n", "Kanun iş sağlığını düzenler (s. 1).\n", "## Değerlendirme\nÖnemli."]


@pytest.fixture
def library(
    make_service: Callable[..., IngestionService], deneme_pdf: bytes, isg_pdf: bytes
) -> Library:
    ingestion = make_service()
    deneme = ingestion.ingest(deneme_pdf, "deneme.pdf")
    isg = ingestion.ingest(isg_pdf, "isg_kanunu_6331.pdf")
    return Library(ingestion, deneme.id, isg.id)


def make_analysis(
    settings: Settings, library: Library, provider: FakeProvider
) -> tuple[AnalysisService, AnalysisRepository]:
    repo = AnalysisRepository(make_session_factory(create_db_engine(settings.db_path)))
    service = AnalysisService(settings, library.ingestion, repo, FakeModels(provider))
    return service, repo


def prompt_text(provider: FakeProvider, index: int) -> str:
    prompt = provider.prompts[index]
    assert isinstance(prompt, ChatPrompt)
    return prompt.messages[-1].content


# ---------------------------------------------------------------- yardımcılar
def test_split_sections_keeps_page_labels_and_budget() -> None:
    pages = [Page(n, f"Sayfa {n} metni. " * 20) for n in range(1, 8)] + [Page(8, "   ")]
    sections = split_sections(pages, budget=900)
    assert len(sections) > 1
    assert all(len(s.text) <= 900 for s in sections)
    assert sections[0].first_page == 1
    assert sections[-1].last_page == 7  # boş sayfa atlanır
    joined = "\n".join(s.text for s in sections)
    for n in range(1, 8):
        assert joined.count(f"[Sayfa {n}]") == 1


def test_split_sections_splits_a_huge_page() -> None:
    sections = split_sections([Page(3, "x" * 5000)], budget=1000)
    assert len(sections) >= 5
    assert all(s.first_page == s.last_page == 3 for s in sections)
    assert all(s.text.startswith("[Sayfa 3]") for s in sections)


def test_clean_notes_keeps_only_bullets() -> None:
    raw = "İşte notlar:\n- Birinci (s. 1)\n* İkinci (s. 2)\n1. Üçüncü (s. 3)\n\nSon söz."
    assert clean_notes(raw) == "- Birinci (s. 1)\n- İkinci (s. 2)\n- Üçüncü (s. 3)"


# ---------------------------------------------------------------- servis
SHORT_TEXT = "Kısa not.\n\nToplantı 12 Mart'ta yapılacak. Bütçe 4500 TL.\n".encode()


def test_short_document_single_report_then_cached(settings: Settings, library: Library) -> None:
    provider = FakeProvider(REPORT)
    service, repo = make_analysis(settings, library, provider)
    short = library.ingestion.ingest(SHORT_TEXT, "kisa_not.txt").id
    assert service.get(short) is None

    events = list(service.analyze(short))
    assert isinstance(events[0], AnalysisStatus)
    tokens = "".join(e.text for e in events if isinstance(e, AnalysisToken))
    assert tokens == "".join(REPORT)
    done = events[-1]
    assert isinstance(done, AnalysisDone) and not done.cached
    assert done.analysis.prompt_version == REPORT_TEMPLATE
    assert done.analysis.metrics["sections"] == 1
    # Kısa doküman: tek çağrı, metnin kendisi [Sayfa N] işaretleriyle rapora gider
    assert len(provider.prompts) == 1
    assert "[Sayfa 1]" in prompt_text(provider, 0)

    assert "4500 TL" in prompt_text(provider, 0)

    stored = service.get(short)
    assert stored is not None and stored.content == "".join(REPORT).strip()

    # İkinci istek: model çalışmaz, saklı rapor döner
    again = list(service.analyze(short))
    assert len(again) == 1 and isinstance(again[0], AnalysisDone) and again[0].cached
    assert len(provider.prompts) == 1

    # force: yeniden üretilir
    list(service.analyze(short, force=True))
    assert len(provider.prompts) == 2

    # F11.5: başka sohbet modeliyle (ör. önden analiz 3B) yazılmış rapor kullanılır
    other = list(service.analyze(short, "ministral-8b"))
    assert len(other) == 1 and isinstance(other[0], AnalysisDone) and other[0].cached
    assert other[0].analysis.model_id == "ministral-3b"
    assert len(provider.prompts) == 2


def test_long_document_map_reduce(settings: Settings, library: Library) -> None:
    provider = FakeProvider(["- Not bir (s. 2)\n", "- Not iki (s. 3)"])
    service, _ = make_analysis(settings, library, provider)

    events = list(service.analyze(library.isg))
    statuses = [e.message for e in events if isinstance(e, AnalysisStatus)]
    assert any("okunuyor" in s for s in statuses)
    assert statuses[-1] == "Rapor yazılıyor"
    ratios = [e.ratio for e in events if isinstance(e, AnalysisStatus)]
    assert ratios == sorted(ratios)
    done = events[-1]
    assert isinstance(done, AnalysisDone)
    sections = done.analysis.metrics["sections"]
    assert sections > 1
    assert len(provider.prompts) == sections + 1  # her bölüme not + bir rapor
    report_prompt = prompt_text(provider, -1)
    assert "- Not bir (s. 2)" in report_prompt
    assert "isg_kanunu_6331.pdf" in report_prompt


def test_provider_error_is_reported_and_nothing_saved(settings: Settings, library: Library) -> None:
    provider = FakeProvider([], fail=ProviderError(detail="çöktü"))
    service, _ = make_analysis(settings, library, provider)
    events = list(service.analyze(library.deneme))
    assert isinstance(events[-1], AnalysisError)
    assert events[-1].code == ProviderError.code
    assert service.get(library.deneme) is None


def test_cancel_saves_nothing(settings: Settings, library: Library) -> None:
    provider = FakeProvider(REPORT)
    service, _ = make_analysis(settings, library, provider)
    cancel = threading.Event()
    for event in service.analyze(library.deneme, cancel=cancel):
        if isinstance(event, AnalysisToken):
            cancel.set()
    assert service.get(library.deneme) is None


def test_analysis_removed_with_document(settings: Settings, library: Library) -> None:
    service, repo = make_analysis(settings, library, FakeProvider(REPORT))
    list(service.analyze(library.deneme))
    assert repo.get(library.deneme) is not None
    library.ingestion.delete(library.deneme)
    assert repo.get(library.deneme) is None


def test_non_chat_model_falls_back_to_default(settings: Settings, library: Library) -> None:
    service, _ = make_analysis(settings, library, FakeProvider(REPORT))
    assert service.model_for("bilge-9b") == settings.default_model
    assert service.model_for("ministral-8b") == "ministral-8b"
    assert service.model_for(None) == settings.default_model


# ---------------------------------------------------------------- sohbette özet
def chat_with_analysis(
    settings: Settings, library: Library, provider: FakeProvider
) -> tuple[ChatService, ConversationRepository]:
    chat, conversations, _ = make_chat(settings, library, provider)
    chat.analysis, _repo = make_analysis(settings, library, provider)
    return chat, conversations


def test_summary_request_routes_to_document_analysis(settings: Settings, library: Library) -> None:
    provider = FakeProvider(REPORT)
    chat, conversations = chat_with_analysis(settings, library, provider)
    short = library.ingestion.ingest(SHORT_TEXT, "kisa_not.txt").id
    conversation = conversations.create(scope=[short])

    events = list(chat.ask(ChatRequest(conversation.id, "Bu dokümanı özetler misin?")))
    meta = events[0]
    assert isinstance(meta, MetaEvent)
    assert meta.prompt_version == REPORT_TEMPLATE
    assert [s["document_id"] for s in meta.sources] == [short]
    assert any(isinstance(e, StatusEvent) for e in events)
    text = "".join(e.text for e in events if isinstance(e, TokenOut))
    assert text == "".join(REPORT)
    done = events[-1]
    assert isinstance(done, DoneOut) and done.status == "answered"

    answer = conversations.messages(conversation.id)[-1]
    assert answer.prompt_version == REPORT_TEMPLATE
    assert answer.content == "".join(REPORT).strip()
    log = conversations.query_logs()[-1]
    assert log["settings"]["route"] == "document_analysis"

    # İkinci kez: saklı rapor, model çalışmaz
    calls = len(provider.prompts)
    again = list(chat.ask(ChatRequest(conversation.id, "Dokümanı özetle")))
    assert "".join(e.text for e in again if isinstance(e, TokenOut)) == "".join(REPORT).strip()
    assert len(provider.prompts) == calls


def test_summary_of_two_documents_has_headings(settings: Settings, library: Library) -> None:
    provider = FakeProvider(["- Not (s. 1)"])
    chat, conversations = chat_with_analysis(settings, library, provider)
    conversation = conversations.create(scope=[library.deneme, library.isg])
    events = list(chat.ask(ChatRequest(conversation.id, "Belgeleri özetle")))
    text = "".join(e.text for e in events if isinstance(e, TokenOut))
    assert "# deneme.pdf" in text and "# isg_kanunu_6331.pdf" in text
    assert isinstance(events[-1], DoneOut)


def test_ordinary_question_still_uses_search(settings: Settings, library: Library) -> None:
    provider = FakeProvider(["Cevap [1]"])
    chat, conversations = chat_with_analysis(settings, library, provider)
    conversation = conversations.create(scope=[library.isg])
    events = list(chat.ask(ChatRequest(conversation.id, "İşverenin yükümlülükleri nelerdir?")))
    meta = next(e for e in events if isinstance(e, MetaEvent))
    assert meta.prompt_version == "rag_chat@v1"


def test_truncated_report_is_marked(settings: Settings, library: Library) -> None:
    class CutProvider(FakeProvider):
        def stream(self, prompt, params, cancel=None):  # type: ignore[no-untyped-def]
            yield TokenEvent("## Özet\nYarım")
            yield DoneEvent(Usage(stop_reason="length"))

    service, _ = make_analysis(settings, library, CutProvider([]))
    short = library.ingestion.ingest(SHORT_TEXT, "kisa_not.txt").id
    done = list(service.analyze(short))[-1]
    assert isinstance(done, AnalysisDone)
    assert done.analysis.content.endswith("burada kesildi.)*")
    assert done.analysis.metrics["truncated"] is True
