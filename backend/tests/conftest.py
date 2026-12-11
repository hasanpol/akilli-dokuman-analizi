"""Bütün testler için ortak hazırlık.

En önemli kural: testler gerçek data/ klasörüne ASLA yazmaz. Aşağıdaki otomatik fikstür
her testte ADA_DATA_DIR'i geçici bir klasöre yönlendirir (v1'de testler gerçek kütüphaneyi
silebiliyordu, PLAN A4).
"""

from collections.abc import Iterator
from pathlib import Path

import pytest

from app.core.config import PROJECT_ROOT, Settings, get_settings

# Test dokümanları (F2.1: v1 Veri/ klasöründen kopyalandı).
DATASETS = PROJECT_ROOT / "eval" / "datasets"


@pytest.fixture(autouse=True)
def isolated_data_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    data_dir = tmp_path / "data"
    monkeypatch.setenv("ADA_DATA_DIR", str(data_dir))
    get_settings.cache_clear()
    yield data_dir
    get_settings.cache_clear()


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
