"""F11.5: önden analiz. Kısa doküman kendiliğinden analiz edilir, kullanıcı işi onu durdurur,
biten bölümler yeniden üretilmez, BİLGE etkinken çalışmaz.

Gerçek parçalar: SQLite, Chroma, sayfa metinleri, istem şablonları. Sahte parça: model.
"""

import threading
import time
from collections.abc import Callable, Iterator

import pytest
from test_chat_service import FakeModels, FakeProvider, Library

from app.core.config import Settings
from app.llm.base import GenerationParams, Prompt, StreamEvent
from app.services import prefetch as prefetch_module
from app.services.analysis import AnalysisService
from app.services.ingestion import IngestionService
from app.services.prefetch import AnalysisPrefetcher
from app.storage.db import create_db_engine, make_session_factory
from app.storage.repositories.analyses import AnalysisRepository

NOTES = ["- Bir bilgi (s. 1)\n"]


class SlowProvider(FakeProvider):
    """Her token arasında bekler: önden analizi yarıda kesmeye zaman kalsın."""

    def __init__(self, delay: float) -> None:
        super().__init__(NOTES * 3)
        self.delay = delay
        self.started = threading.Event()

    def stream(
        self, prompt: Prompt, params: GenerationParams, cancel: threading.Event | None = None
    ) -> Iterator[StreamEvent]:
        self.started.set()
        for event in super().stream(prompt, params, cancel):
            time.sleep(self.delay)
            yield event


@pytest.fixture
def library(
    make_service: Callable[..., IngestionService], deneme_pdf: bytes, isg_pdf: bytes
) -> Library:
    ingestion = make_service()
    deneme = ingestion.ingest(deneme_pdf, "deneme.pdf")
    isg = ingestion.ingest(isg_pdf, "isg_kanunu_6331.pdf")
    return Library(ingestion, deneme.id, isg.id)


def build(
    settings: Settings, library: Library, provider: FakeProvider, **overrides: object
) -> tuple[AnalysisPrefetcher, AnalysisService, FakeModels]:
    configured = settings.model_copy(update={"analysis_prefetch": True, **overrides})
    repo = AnalysisRepository(make_session_factory(create_db_engine(configured.db_path)))
    models = FakeModels(provider)
    analysis = AnalysisService(configured, library.ingestion, repo, models)
    return AnalysisPrefetcher(configured, library.ingestion, analysis, models), analysis, models


def wait_until(condition: Callable[[], bool], timeout: float = 10.0) -> None:
    deadline = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < deadline, "süre doldu"
        time.sleep(0.02)


@pytest.fixture(autouse=True)
def quick_quiet(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(prefetch_module, "QUIET_SECONDS", 0.05)


def test_kisa_dokuman_kendiliginden_analiz_edilir(settings: Settings, library: Library) -> None:
    prefetcher, analysis, _ = build(
        settings, library, FakeProvider(NOTES), analysis_prefetch_max_pages=10
    )
    assert prefetcher.state(library.deneme) == "none"
    prefetcher.start()  # açılışta analizi olmayan kısa dokümanlar sıraya girer
    try:
        wait_until(lambda: prefetcher.state(library.deneme) == "ready")
        assert prefetcher.state(library.isg) == "none"  # 28 sayfa > 10: sıraya girmez
        assert prefetcher.schedule(library.isg) is False
        assert prefetcher.schedule(library.deneme) is False  # rapor zaten var
        assert analysis.get(library.deneme) is not None
    finally:
        prefetcher.stop()


def test_kapaliysa_hic_calismaz(settings: Settings, library: Library) -> None:
    prefetcher, _, models = build(settings, library, FakeProvider(NOTES), analysis_prefetch=False)
    prefetcher.start()
    assert prefetcher.schedule(library.deneme) is False
    prefetcher.stop()
    assert models.activated == []


def test_kullanici_isi_durdurur_biten_bolumler_yeniden_uretilmez(
    settings: Settings, library: Library
) -> None:
    provider = SlowProvider(delay=0.01)
    prefetcher, _, _ = build(settings, library, provider, num_ctx=2048)
    prefetcher.start()
    try:
        prefetcher.schedule(library.isg)
        wait_until(lambda: len(provider.prompts) >= 3)  # birkaç bölüm bitti
        with prefetcher.interactive():
            wait_until(lambda: prefetcher.state(library.isg) == "queued")
            asked = len(provider.prompts)
            time.sleep(0.2)
            assert len(provider.prompts) == asked  # kullanıcı işi sürerken model boşta
        wait_until(lambda: prefetcher.state(library.isg) == "ready", timeout=30)
    finally:
        prefetcher.stop()
    # Kesintisiz analizde kaç istem gerekiyorsa o kadar (+ yarıda kalan tek bölüm).
    texts = [str(p) for p in provider.prompts]
    assert len(texts) - len(set(texts)) <= 1


def test_bilge_etkinken_beklenir(settings: Settings, library: Library) -> None:
    prefetcher, _, models = build(settings, library, FakeProvider(NOTES))
    models.active_model_id = "bilge-9b"  # type: ignore[attr-defined]
    prefetcher.start()
    try:
        prefetcher.schedule(library.deneme)
        time.sleep(0.3)
        assert prefetcher.state(library.deneme) == "queued"
        assert models.activated == []
        models.active_model_id = "ministral-3b"  # type: ignore[attr-defined]
        wait_until(lambda: prefetcher.state(library.deneme) == "ready")
    finally:
        prefetcher.stop()


def test_silinen_dokuman_siradan_cikar(settings: Settings, library: Library) -> None:
    prefetcher, _, models = build(settings, library, FakeProvider(NOTES))
    models.active_model_id = "bilge-9b"  # type: ignore[attr-defined]
    prefetcher.start()
    try:
        prefetcher.schedule(library.deneme)
        prefetcher.forget(library.deneme)
        assert prefetcher.state(library.deneme) == "none"
    finally:
        prefetcher.stop()


def test_sira_sinirini_asan_dokuman_beklemez(settings: Settings, library: Library) -> None:
    """F14: toplu yüklemede sıra dolunca kalan dokümanların analizi istenince yapılır."""
    prefetcher, _, _ = build(
        settings, library, FakeProvider(NOTES), analysis_prefetch_max_queue=1
    )  # işçi başlatılmadı: sıra boşalmaz
    assert prefetcher.schedule(library.deneme) is True
    assert prefetcher.schedule(library.isg) is False
    assert prefetcher.state(library.isg) == "none"
