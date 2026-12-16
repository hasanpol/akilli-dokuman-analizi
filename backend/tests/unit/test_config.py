"""F1.1: ayarlar ve mutlak yollar."""

import os
from pathlib import Path

import pytest

from app.core.config import PROJECT_ROOT, get_settings


def test_proje_koku_dogru() -> None:
    assert (PROJECT_ROOT / "AGENTS.md").exists()
    assert (PROJECT_ROOT / "backend" / "pyproject.toml").exists()


def test_testler_gecici_klasoru_kullanir(isolated_data_dir: Path) -> None:
    s = get_settings()
    assert s.data_dir == isolated_data_dir
    assert s.data_dir != PROJECT_ROOT / "data"


def test_yollar_calisma_klasorunden_bagimsiz(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, isolated_data_dir: Path
) -> None:
    # Programı bambaşka bir klasörden çalıştırmak (v1'de kütüphanenin boş açılma sebebi)
    monkeypatch.chdir(tmp_path)
    get_settings.cache_clear()
    s = get_settings()
    assert s.db_path == isolated_data_dir / "app.db"
    assert s.db_path.is_absolute()


def test_goreli_data_dir_proje_kokune_gore_cozulur(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ADA_DATA_DIR", "data_test_goreli")
    get_settings.cache_clear()
    assert get_settings().data_dir == PROJECT_ROOT / "data_test_goreli"


def test_v1_varsayilanlari_korunur() -> None:
    s = get_settings()
    assert (s.chunk_size, s.chunk_overlap, s.top_k, s.num_ctx, s.history_turns) == (
        500,
        50,
        4,
        8192,  # K-38 (F11.4): v1 4096 kullanıyordu
        3,
    )
    assert s.embedding_model == "embeddinggemma"
    assert s.default_model == "ministral-3b"


def test_ensure_dirs_klasorleri_olusturur(isolated_data_dir: Path) -> None:
    s = get_settings()
    s.ensure_dirs()
    for folder in (s.chroma_dir, s.documents_dir, s.logs_dir):
        assert folder.is_dir()
    assert os.fspath(s.chroma_dir).startswith(os.fspath(isolated_data_dir))


def test_8b_ayarlari_yalniz_8byi_degistirir() -> None:
    s = get_settings().model_copy(update={"top_k_8b": 8, "prompt_chat_8b": "rag_chat@v3"})
    assert (s.top_k_for("ministral-8b"), s.top_k_for("ministral-3b")) == (8, s.top_k)
    assert s.prompt_chat_for("ministral-8b") == "rag_chat@v3"
    assert s.prompt_chat_for("ministral-3b") == s.prompt_chat
    plain = s.model_copy(update={"top_k_8b": None, "prompt_chat_8b": None})
    assert plain.top_k_for("ministral-8b") == plain.top_k
    assert plain.prompt_chat_for("ministral-8b") == plain.prompt_chat
