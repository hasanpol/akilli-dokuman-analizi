"""ModelManager: VRAM politikası (V1–V3), uygunluk, boşta kapatma; gerçek geçiş testi."""

import subprocess
import threading
import time
from pathlib import Path
from typing import Any

import pytest

from app.core.config import Settings
from app.core.errors import ModelStartError, ModelUnavailableError
from app.llm.base import CompletionPrompt, GenerationParams, TokenEvent, collect, messages
from app.llm.llamacpp_provider import LlamaCppProvider
from app.llm.manager import ModelManager
from app.llm.ollama_provider import OllamaProvider


class FakeOllama:
    def __init__(self, installed: list[str], up: bool = True) -> None:
        self.installed = installed
        self.loaded: set[str] = set()
        self.up = up
        self.unloaded: list[str] = []

    def list(self) -> dict[str, Any]:
        if not self.up:
            raise ConnectionError("kapalı")
        return {"models": [{"model": m} for m in self.installed]}

    def ps(self) -> dict[str, Any]:
        return {"models": [{"model": m} for m in self.loaded]}

    def generate(self, model: str, prompt: str, keep_alive: int) -> None:
        assert keep_alive == 0
        self.unloaded.append(model)
        self.loaded.discard(model)


class FakeProcess:
    instances: list["FakeProcess"] = []

    def __init__(self, config: Any, fail: bool = False) -> None:
        self.config = config
        self.running = False
        self.fail = fail
        FakeProcess.instances.append(self)

    def start(self) -> None:
        self.running = True

    def wait_ready(self, timeout: float = 120.0, interval: float = 0.25) -> float:
        if self.fail:
            self.running = False
            raise ModelStartError(detail="çöktü")
        return 0.1

    def stop(self, timeout: float = 10.0) -> None:
        self.running = False

    def is_running(self) -> bool:
        return self.running


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def bilge_settings(settings: Settings, tmp_path: Path) -> Settings:
    gguf, exe = tmp_path / "bilge.gguf", tmp_path / "llama-server.exe"
    gguf.write_bytes(b"x")
    exe.write_bytes(b"x")
    return settings.model_copy(update={"bilge_model_path": gguf, "llama_server_path": exe})


ALL = ["ministral-3:3b", "ministral-3:8b", "embeddinggemma:latest"]


def make(settings: Settings, client: FakeOllama, clock: Clock | None = None, fail: bool = False):
    FakeProcess.instances = []
    return ModelManager(
        settings,
        ollama_client=client,
        process_factory=lambda cfg: FakeProcess(cfg, fail),
        clock=clock or Clock(),
    )


def test_durumlar(bilge_settings: Settings) -> None:
    states = {s.id: s for s in make(bilge_settings, FakeOllama(ALL[:1])).statuses()}
    assert states["ministral-3b"].state == "ready"
    assert states["ministral-8b"].state == "missing"
    assert "ollama pull ministral-3:8b" in states["ministral-8b"].detail
    assert states["bilge-9b"].state == "ready" and not states["bilge-9b"].loaded
    assert "Bilge ile geliştirilmiştir" in states["bilge-9b"].note


def test_ollama_kapali_ve_bilge_yollari_yok(settings: Settings) -> None:
    unset = settings.model_copy(update={"bilge_model_path": None, "llama_server_path": None})
    states = {s.id: s.state for s in make(unset, FakeOllama(ALL, up=False)).statuses()}
    assert states == {"ministral-3b": "offline", "ministral-8b": "offline", "bilge-9b": "missing"}


def test_v2_bilge_secilince_ollama_bosaltilir(bilge_settings: Settings) -> None:
    client = FakeOllama(ALL)
    client.loaded = {"ministral-3:3b", "embeddinggemma:latest"}
    manager = make(bilge_settings, client)
    messages_seen: list[str] = []
    provider = manager.ensure_ready("bilge-9b", messages_seen.append).inner
    assert isinstance(provider, LlamaCppProvider)
    assert client.unloaded == ["ministral-3:3b"]  # embedding modeline dokunulmaz (V4)
    assert messages_seen == ["BİLGE yükleniyor…"]
    assert FakeProcess.instances[0].running
    assert manager.active_model_id == "bilge-9b"
    # ikinci kez: sunucu zaten açık, yeniden başlatılmaz
    manager.ensure_ready("bilge-9b")
    assert len(FakeProcess.instances) == 1


def test_v3_ve_v1_ollama_gecisleri(bilge_settings: Settings) -> None:
    client = FakeOllama(ALL)
    manager = make(bilge_settings, client)
    manager.ensure_ready("bilge-9b")
    provider = manager.ensure_ready("ministral-8b").inner
    assert isinstance(provider, OllamaProvider) and provider.model == "ministral-3:8b"
    assert not FakeProcess.instances[0].running  # V3
    client.loaded = {"ministral-3:8b"}
    manager.ensure_ready("ministral-3b")
    assert client.unloaded == ["ministral-3:8b"]  # V1


def test_kurulu_olmayan_ve_bilinmeyen_model(bilge_settings: Settings) -> None:
    manager = make(bilge_settings, FakeOllama(ALL[:1]))
    with pytest.raises(ModelUnavailableError) as info:
        manager.ensure_ready("ministral-8b")
    assert "ollama pull ministral-3:8b" in info.value.user_message
    with pytest.raises(ModelUnavailableError):
        manager.ensure_ready("gpt-5")


def test_bilge_baslamazsa_durum_temiz(bilge_settings: Settings) -> None:
    manager = make(bilge_settings, FakeOllama(ALL), fail=True)
    with pytest.raises(ModelStartError):
        manager.ensure_ready("bilge-9b")
    status = {s.id: s for s in manager.statuses()}["bilge-9b"]
    assert status.state == "ready" and not status.loaded


def test_bostayken_kapatma(bilge_settings: Settings) -> None:
    clock = Clock()
    manager = make(bilge_settings, FakeOllama(ALL), clock)
    manager.ensure_ready("bilge-9b")
    clock.now += 14 * 60
    assert not manager.shutdown_if_idle()
    manager.touch()
    clock.now += 15 * 60
    assert manager.shutdown_if_idle()
    assert not FakeProcess.instances[0].running
    assert manager.active_model_id is None


def vram_mib() -> int:
    out = subprocess.run(
        ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return int(out.strip().splitlines()[0])


@pytest.mark.ollama
@pytest.mark.bilge
def test_gercek_gecis_3b_bilge_8b_3b(
    settings: Settings, capsys: pytest.CaptureFixture[str]
) -> None:
    """PLAN F3.3 kabulü: 3B → BİLGE → 8B → 3B geçişi bellek hatası olmadan."""
    if not (settings.bilge_model_path and settings.llama_server_path):
        pytest.skip(".env'de BİLGE yolları yok")
    manager = ModelManager(settings)
    chat = messages(("user", "Türkiye'nin başkenti neresidir? Tek kelimeyle cevap ver."))
    base = CompletionPrompt("Soru: Türkiye'nin başkenti neresidir?\nCevap:")
    params = GenerationParams(max_tokens=16, seed=1, stop=("\n",))
    log = []
    try:
        for model_id in ("ministral-3b", "bilge-9b", "ministral-8b", "ministral-3b"):
            provider = manager.ensure_ready(model_id)
            prompt = base if model_id == "bilge-9b" else chat
            text, usage = collect(provider.stream(prompt, params))
            assert "Ankara" in text, (model_id, text)
            log.append(f"{model_id}: VRAM {vram_mib()} MiB, {usage.total_ms:.0f} ms")
            assert vram_mib() < 6100
    finally:
        manager.shutdown()
        for spec_source in ("ministral-3:3b", "ministral-3:8b"):
            OllamaProvider(spec_source, settings.ollama_host).unload()
    with capsys.disabled():
        print("\n" + "\n".join(log))


# ---------------------------------------------------------------- F11.2 ısınma
class _WarmProvider:
    """Akarken yöneticinin durumuna bakan sahte sağlayıcı."""

    def __init__(self, manager: ModelManager) -> None:
        self.manager = manager
        self.seen_state = ""

    def stream(self, prompt: Any, params: GenerationParams, cancel: Any = None) -> Any:
        state = {s.id: s for s in self.manager.statuses()}["ministral-3b"]
        self.seen_state = f"{state.state}:{state.detail}"
        assert params.max_tokens == 1
        yield from ()


def test_isinma_sirasinda_durum_isiniyor(
    settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    manager = make(settings, FakeOllama(ALL))
    provider = _WarmProvider(manager)
    monkeypatch.setattr(manager, "ensure_ready", lambda model_id, on_status=None: provider)
    assert manager.warm_up("ministral-3b") is True
    assert provider.seen_state == "loading:Isınıyor…"
    after = {s.id: s for s in manager.statuses()}["ministral-3b"]
    assert after.state == "ready"


def test_bilge_isitilmaz(bilge_settings: Settings) -> None:
    manager = make(bilge_settings, FakeOllama(ALL))
    assert manager.warm_up("bilge-9b") is False
    assert FakeProcess.instances == []  # llama-server açılmadı


def test_isinma_hatasi_uygulamayi_durdurmaz(settings: Settings) -> None:
    manager = make(settings, FakeOllama(ALL[2:]))  # 3B kurulu değil
    assert manager.warm_up("ministral-3b") is False
    assert {s.id: s for s in manager.statuses()}["ministral-3b"].state == "missing"


# ---------------------------------------------------------------- F14: 8B ve sıralayıcı sunucuda
@pytest.fixture
def server_settings(bilge_settings: Settings, tmp_path: Path) -> Settings:
    large, reranker = tmp_path / "8b.gguf", tmp_path / "reranker.gguf"
    large.write_bytes(b"x")
    reranker.write_bytes(b"x")
    return bilge_settings.model_copy(
        update={
            "ministral_8b_model_path": large,
            "reranker_model_path": reranker,
            "retriever": "rerank",
        }
    )


def test_8b_dosyasi_varsa_sunucuda_calisir(server_settings: Settings) -> None:
    client = FakeOllama(ALL[:1])  # 8B Ollama'da kurulu değil: gerekmiyor
    client.loaded = {"ministral-3:3b"}
    manager = make(server_settings, client)
    seen: list[str] = []
    provider = manager.ensure_ready("ministral-8b", seen.append).inner
    assert isinstance(provider, LlamaCppProvider) and provider.label == "ministral-8b"
    assert seen == ["Ministral 8B yükleniyor…"] and client.unloaded == ["ministral-3:3b"]
    chat, reranker = FakeProcess.instances
    assert "--jinja" in chat.config.command() and chat.config.ctx == server_settings.num_ctx
    assert "--reranking" in reranker.config.command()
    assert manager.reranker_url() == reranker.config.base_url
    states = {s.id: s for s in manager.statuses()}
    assert states["ministral-8b"].state == "ready" and states["ministral-8b"].loaded
    assert not states["bilge-9b"].loaded


def test_bilge_8byi_ve_siralayiciyi_kapatir(server_settings: Settings) -> None:
    manager = make(server_settings, FakeOllama(ALL))
    manager.ensure_ready("ministral-8b")
    manager.ensure_ready("bilge-9b")
    large, reranker, bilge = FakeProcess.instances
    assert (large.running, reranker.running, bilge.running) == (False, False, True)  # V3, V5
    assert manager.reranker_url() is None
    manager.ensure_ready("ministral-3b")  # Ollama modeli: sunucu kapanır, sıralayıcı açılır
    assert not bilge.running and manager.reranker_url() is not None


def test_siralayici_acilamazsa_sohbet_surer(server_settings: Settings) -> None:
    manager = make(server_settings, FakeOllama(ALL))
    manager._process_factory = lambda cfg: FakeProcess(cfg, fail="--reranking" in cfg.command())
    manager.ensure_ready("ministral-8b")
    assert manager.reranker_url() is None
    manager.ensure_ready("ministral-8b")
    assert len(FakeProcess.instances) == 2  # her soruda yeniden denenmez


def test_8b_bosta_kalinca_ikisi_de_kapanir(server_settings: Settings) -> None:
    clock = Clock()
    manager = make(server_settings, FakeOllama(ALL), clock)
    manager.ensure_ready("ministral-8b")
    clock.now += 20 * 60
    assert not manager.shutdown_if_idle()  # 15 dk yalnız BİLGE için
    clock.now += 40 * 60
    assert manager.shutdown_if_idle()
    assert not any(p.running for p in FakeProcess.instances)


def test_8b_sunucusu_acilamazsa_ollamaya_doner(server_settings: Settings) -> None:
    def factory(config: Any) -> FakeProcess:
        return FakeProcess(config, fail="--jinja" in config.command())

    manager = make(server_settings, FakeOllama(ALL))
    manager._process_factory = factory
    seen: list[str] = []
    assert isinstance(manager.ensure_ready("ministral-8b", seen.append).inner, OllamaProvider)
    assert "yedek kipte" in seen[-1]
    started = len(FakeProcess.instances)
    manager.ensure_ready("ministral-8b")
    assert len(FakeProcess.instances) == started  # her soruda yeniden denenmez

    manager = make(server_settings, FakeOllama(ALL[:1]))  # Ollama'da da yok: asıl hata görünür
    manager._process_factory = factory
    with pytest.raises(ModelStartError):
        manager.ensure_ready("ministral-8b")


def test_3b_ile_acik_kalan_siralayici_da_bosta_kapanir(server_settings: Settings) -> None:
    clock = Clock()
    manager = make(server_settings, FakeOllama(ALL), clock)
    manager.ensure_ready("ministral-3b")
    assert manager.reranker_url() is not None and not manager.shutdown_if_idle()
    clock.now += 61 * 60
    assert manager.shutdown_if_idle() and manager.reranker_url() is None


# ---------------------------------------------------------------- V6: süren cevap kesilmez
class _SlowProvider:
    """Parçalarını `release` kurulunca bitiren sahte sağlayıcı."""

    name = "sahte"

    def __init__(self) -> None:
        self.release = threading.Event()

    def stream(self, prompt: Any, params: GenerationParams, cancel: Any = None) -> Any:
        yield TokenEvent("a")
        assert self.release.wait(5)
        yield TokenEvent("b")


def test_suren_cevap_bitmeden_model_degismez(server_settings: Settings) -> None:
    manager = make(server_settings, FakeOllama(ALL))
    provider = manager.ensure_ready("ministral-8b")
    slow = _SlowProvider()
    manager._provider = slow
    stream = provider.stream(messages(("user", "x")), GenerationParams())
    assert next(stream) == TokenEvent("a")

    seen: list[str] = []
    other = threading.Thread(target=manager.ensure_ready, args=("bilge-9b", seen.append))
    other.start()
    deadline = time.monotonic() + 5
    while not seen and time.monotonic() < deadline:
        time.sleep(0.01)
    large = FakeProcess.instances[0]
    assert "bekleniyor" in seen[0] and large.running  # 8B hâlâ açık
    assert not manager.shutdown_if_idle()

    slow.release.set()
    assert next(stream) == TokenEvent("b")
    assert list(stream) == []
    other.join(5)
    assert not large.running and manager.active_model_id == "bilge-9b"


def test_araya_model_girerse_sonraki_uretim_kendi_modelini_geri_yukler(
    server_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Uzun analiz sürerken başka modelle soru sorulabilir; analiz kaldığı yerden sürer."""
    monkeypatch.setattr("app.llm.manager.RESERVE_SECONDS", 0.0)
    manager = make(server_settings, FakeOllama(ALL))
    manager.ensure_ready("ministral-8b")
    manager.ensure_ready("bilge-9b")
    with manager.in_use("ministral-8b") as inner:
        assert isinstance(inner, LlamaCppProvider) and inner.label == "ministral-8b"
        assert manager.active_model_id == "ministral-8b"


def test_coken_sunucu_sonraki_uretimde_yeniden_acilir(server_settings: Settings) -> None:
    manager = make(server_settings, FakeOllama(ALL))
    manager.ensure_ready("ministral-8b")
    FakeProcess.instances[0].running = False  # süreç öldü
    with manager.in_use("ministral-8b"):
        assert FakeProcess.instances[-1].running and len(FakeProcess.instances) == 3


def test_hazirlanan_model_ilk_sorusuna_kadar_bekletilir(server_settings: Settings) -> None:
    """Analizin sonraki bölümü, yeni hazırlanan modeli ilk cevabını veremeden kapatmasın."""
    manager = make(server_settings, FakeOllama(ALL))
    manager.ensure_ready("bilge-9b")
    assert manager._reserved_for_other("ministral-8b")
    with manager.in_use("bilge-9b"):
        pass
    assert not manager._reserved_for_other("ministral-8b")
