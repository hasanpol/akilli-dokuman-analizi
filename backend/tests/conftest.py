"""Bütün testler için ortak hazırlık.

En önemli kural: testler gerçek data/ klasörüne ASLA yazmaz. Aşağıdaki otomatik fikstür
her testte ADA_DATA_DIR'i geçici bir klasöre yönlendirir (v1'de testler gerçek kütüphaneyi
silebiliyordu, PLAN A4).
"""

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import Engine

from app.core.config import PROJECT_ROOT, Settings, get_settings
from app.storage import db as db_module

# Test dokümanları (F2.1: v1 Veri/ klasöründen kopyalandı).
DATASETS = PROJECT_ROOT / "eval" / "datasets"

CLASSIC_PIPELINE = {
    "chunker": "recursive",
    "chunk_size": "500",
    "chunk_overlap": "50",
    "top_k": "4",
    "retriever": "dense",
    "skip_superseded": "false",
    "followup_rule": "v1",
    "embed_query_prefix": "",
    "embed_document_prefix": "",
    "default_model": "ministral-3b",
    "prompt_chat": "rag_chat@v1",
    "prompt_chat_3b": "rag_chat@v1",
}


@pytest.fixture(autouse=True)
def isolated_data_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    data_dir = tmp_path / "data"
    monkeypatch.setenv("ADA_DATA_DIR", str(data_dir))
    # Testler derlenmiş frontend'in varlığına bağlı olmasın (F9.1): varsayılan yalnız API.
    # Üretim modunu sınayan testler `settings.frontend_dist`'i kendileri verir.
    monkeypatch.setenv("ADA_FRONTEND_DIST", str(tmp_path / "frontend-dist-yok"))
    # OCR varsayılan olarak kapalı (F10.3): sonuç makinede dil dosyası olup olmamasına bağlı
    # olmasın. OCR'ı sınayan testler `tessdata_dir`'i kendileri verir (doc_samples.OCR_TESSDATA).
    monkeypatch.setenv("ADA_TESSDATA_DIR", str(tmp_path / "tessdata-yok"))
    monkeypatch.setenv("ADA_LIBREOFFICE_PATH", str(tmp_path / "libreoffice-yok" / "soffice.exe"))
    # Testlerin çoğu hattın işleyişini sınar, varsayılanların ne olduğunu değil: v1'in küçük
    # parçaları ve düz araması kısa örnek dokümanlarla çalışır. F14 varsayılanlarını
    # test_config.py ve kendi testleri ayrıca sınar.
    for name, value in CLASSIC_PIPELINE.items():
        monkeypatch.setenv(f"ADA_{name.upper()}", value)
    # .env'deki model dosyaları testlerde gerçek sunucu başlatmasın.
    for name in ("MINISTRAL_8B_MODEL_PATH", "RERANKER_MODEL_PATH"):
        monkeypatch.setenv(f"ADA_{name}", str(tmp_path / "model-yok.gguf"))
    # Açılış ısınması (F11.2) testlerde kapalı: gerçek Ollama'ya dokunmasın.
    monkeypatch.setenv("ADA_WARMUP_ON_START", "false")
    monkeypatch.setenv("ADA_ANALYSIS_PREFETCH", "false")  # önden analiz de (F11.5)
    get_settings.cache_clear()
    yield data_dir
    get_settings.cache_clear()


@pytest.fixture(autouse=True)
def dispose_engines(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Testte kurulan her SQLite motorunu test sonunda kapatır (açık bağlantı uyarısı kalmasın).

    Uygulamada motor tek ve kapanışta bırakılıyor (F4.1); testler ise servisleri tek tek
    kurduğu için motorları burada toplanır.
    """
    created: list[Engine] = []
    real_create_engine = db_module.create_engine

    def tracking(*args: Any, **kwargs: Any) -> Engine:
        engine = real_create_engine(*args, **kwargs)
        created.append(engine)
        return engine

    monkeypatch.setattr(db_module, "create_engine", tracking)
    yield
    for engine in created:
        engine.dispose()


@pytest.fixture
def settings() -> Settings:
    s = get_settings()
    s.ensure_dirs()
    return s


@pytest.fixture
def deneme_pdf() -> bytes:
    return (DATASETS / "documents" / "deneme.pdf").read_bytes()


@pytest.fixture
def isg_pdf() -> bytes:
    return (DATASETS / "documents" / "isg_kanunu_6331.pdf").read_bytes()


@pytest.fixture
def edge_case_dir() -> Path:
    return DATASETS / "edge_cases"
