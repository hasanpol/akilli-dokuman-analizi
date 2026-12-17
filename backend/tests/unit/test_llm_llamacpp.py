"""LlamaCppProvider ve llama-server süreç yönetimi: birim testleri + gerçek BİLGE (@bilge)."""

import json
import threading
from pathlib import Path

import httpx
import pytest

from app.core.config import Settings
from app.core.errors import ModelStartError, ProviderError
from app.llm.base import CompletionPrompt, GenerationParams, TokenEvent, collect, messages
from app.llm.llamacpp_provider import LlamaCppProvider
from app.llm.process import (
    DLL_NOT_FOUND,
    LlamaServerConfig,
    LlamaServerProcess,
    find_cuda_bin_dirs,
)


def sse(*items: dict[str, object]) -> bytes:
    return b"".join(f"data: {json.dumps(i)}\n\n".encode() for i in items)


def fake_server(body: bytes, status: int = 200, seen: list[dict[str, object]] | None = None):
    def handler(request: httpx.Request) -> httpx.Response:
        if seen is not None:
            seen.append(json.loads(request.content))
        return httpx.Response(status, content=body)

    return httpx.Client(transport=httpx.MockTransport(handler))


FINAL = {
    "content": "",
    "stop": True,
    "stop_type": "word",
    "stopping_word": "\n\n",
    "timings": {"prompt_n": 812, "predicted_n": 3},
}


def test_akis_kullanim_ve_istek_govdesi() -> None:
    seen: list[dict[str, object]] = []
    body = sse({"content": "17.30", "stop": False}, {"content": "'da", "stop": False}, FINAL)
    llm = LlamaCppProvider("http://x", client=fake_server(body, seen=seen))
    params = GenerationParams(stop=("\n\n", "\n["), seed=42, top_p=0.9, repeat_penalty=1.1)
    text, usage = collect(llm.stream(CompletionPrompt("### Cevap\n"), params))
    assert text == "17.30'da"
    assert (usage.prompt_tokens, usage.completion_tokens) == (812, 3)
    assert usage.stop_reason == "stop"
    request = seen[0]
    assert request["n_predict"] == 160  # varsayılan (F0.6)
    assert request["stop"] == ["\n\n", "\n["]
    assert request["seed"] == 42 and request["stream"] is True


def test_sinira_takilinca_length() -> None:
    final = {**FINAL, "stop_type": "limit"}
    llm = LlamaCppProvider("http://x", client=fake_server(sse({"content": "a"}, final)))
    _, usage = collect(llm.stream(CompletionPrompt("x"), GenerationParams()))
    assert usage.stop_reason == "length"


def test_iptal() -> None:
    body = sse(*({"content": c, "stop": False} for c in "abcdef"), FINAL)
    llm = LlamaCppProvider("http://x", client=fake_server(body))
    cancel = threading.Event()
    got = []
    for event in llm.stream(CompletionPrompt("x"), GenerationParams(), cancel):
        if isinstance(event, TokenEvent):
            got.append(event.text)
            if len(got) == 2:
                cancel.set()
        else:
            assert event.usage.stop_reason == "cancelled"
    assert got == ["a", "b"]


def test_sohbet_istemi_mesaj_ucuna_gider() -> None:
    """F14.1: Ministral 8B llama-server'da; mesajlar, dilbilgisi ve kullanım bilgisi."""
    seen: list[dict[str, object]] = []
    body = (
        sse(
            {"choices": [{"delta": {"role": "assistant", "content": None}}]},
            {"choices": [{"delta": {"content": "Mer"}}]},
            {"choices": [{"delta": {"content": "haba"}}]},
            {"choices": [{"delta": {}, "finish_reason": "length"}]},
            {"choices": [], "timings": {"prompt_n": 5, "cache_n": 1100, "predicted_n": 2}},
        )
        + b"data: [DONE]\n\n"
    )
    llm = LlamaCppProvider("http://x", client=fake_server(body, seen=seen))
    params = GenerationParams(max_tokens=2, grammar='root ::= "Merhaba"')
    text, usage = collect(llm.stream(messages(("user", "x")), params))
    assert text == "Merhaba"
    assert (usage.prompt_tokens, usage.completion_tokens) == (1105, 2)  # önbellek dahil
    assert usage.stop_reason == "length"
    assert seen[0]["messages"] == [{"role": "user", "content": "x"}]
    assert seen[0]["max_tokens"] == 2 and seen[0]["grammar"] == 'root ::= "Merhaba"'


def test_sunucu_hatasi_ve_baglanti_hatasi() -> None:
    llm = LlamaCppProvider("http://x", client=fake_server(b"bozuk", status=500))
    with pytest.raises(ProviderError):
        collect(llm.stream(CompletionPrompt("x"), GenerationParams()))
    unreachable = LlamaCppProvider("http://127.0.0.1:1")
    with pytest.raises(ProviderError) as info:
        collect(unreachable.stream(CompletionPrompt("x"), GenerationParams()))
    assert "BİLGE" in info.value.user_message


def test_cuda_klasorleri_ve_path(tmp_path: Path) -> None:
    root = tmp_path / "CUDA" / "v13.5"
    (root / "bin" / "x64").mkdir(parents=True)
    dirs = find_cuda_bin_dirs(root / "bin")
    assert dirs[:2] == [root / "bin", root / "bin" / "x64"]
    config = LlamaServerConfig(Path("s.exe"), Path("m.gguf"), cuda_bin_dirs=tuple(dirs[:2]))
    assert config.environment()["PATH"].startswith(f"{root / 'bin'}")
    command = config.command()
    assert command[command.index("-c") + 1] == "4096"
    assert command[command.index("-np") : command.index("-np") + 2] == ["-np", "1"]
    assert "--no-webui" in command


def test_eksik_dosya_baslatmaz(tmp_path: Path) -> None:
    process = LlamaServerProcess(LlamaServerConfig(tmp_path / "yok.exe", tmp_path / "yok.gguf"))
    with pytest.raises(ModelStartError) as info:
        process.start()
    assert "llama-server.exe bulunamadı" in info.value.detail
    assert not process.is_running()


def test_dll_hatasi_aciklamasi(tmp_path: Path) -> None:
    log = tmp_path / "llama-server.log"
    log.write_text("load_backend: ...\nhata satırı\n", encoding="utf-8")
    process = LlamaServerProcess(LlamaServerConfig(Path("s"), Path("m"), log_path=log))
    detail = process._crash_detail(-1073741515)  # 0xC0000135 işaretli hâli
    assert f"0x{DLL_NOT_FOUND:08X}" in detail
    assert "CUDA" in detail and "hata satırı" in detail


@pytest.mark.bilge
def test_gercek_bilge_baslat_cevapla_durdur(settings: Settings) -> None:
    if not (settings.bilge_model_path and settings.llama_server_path):
        pytest.skip(".env'de BİLGE yolları yok")
    config = LlamaServerConfig(
        executable=settings.llama_server_path,
        model_path=settings.bilge_model_path,
        port=settings.llama_server_port,
        log_path=settings.logs_dir / "llama-server.log",
        cuda_bin_dirs=tuple(find_cuda_bin_dirs(settings.cuda_bin_dir)),
    )
    process = LlamaServerProcess(config)
    process.start()
    try:
        ready_s = process.wait_ready(timeout=120)
        assert ready_s < 60
        llm = LlamaCppProvider(config.base_url)
        prompt = CompletionPrompt("Soru: Türkiye'nin başkenti neresidir?\nCevap:")
        text, usage = collect(
            llm.stream(prompt, GenerationParams(max_tokens=24, stop=("\n",), seed=1))
        )
        assert "Ankara" in text
        assert usage.stop_reason in {"stop", "length"}
        assert usage.completion_tokens
        llm.close()
    finally:
        process.stop()
    assert not process.is_running()
