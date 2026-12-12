"""API testleri için ortak hazırlık (F4): sahte servislerle kurulmuş uygulama + TestClient.

Gerçek parçalar: FastAPI uygulaması, SQLite, Chroma, arama, istem şablonları, son işlem.
Sahte parçalar (api_support.py): embedding ve dil modeli. Veri klasörü geçicidir
(kök conftest'in otomatik fikstürü).
"""

from collections.abc import Iterator

import pytest
from api_support import ApiEnv, FakeEmbedder, FakeModels, Library, add_library
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.services.container import Services, build_services


@pytest.fixture
def fake_models() -> FakeModels:
    return FakeModels()


@pytest.fixture
def api(settings: Settings, fake_models: FakeModels) -> Iterator[ApiEnv]:
    """Sahte embedder + sahte modelle kurulmuş uygulama; `with` bloğu yaşam döngüsünü çalıştırır."""
    holder: dict[str, Services] = {}

    def factory(config: Settings) -> Services:
        holder["services"] = build_services(config, embedder=FakeEmbedder(), models=fake_models)
        return holder["services"]

    app = create_app(settings, services_factory=factory, configure_logs=False)
    with TestClient(app, raise_server_exceptions=False) as client:
        yield ApiEnv(client, app, fake_models, holder["services"])


@pytest.fixture
def library(api: ApiEnv, deneme_pdf: bytes, isg_pdf: bytes) -> Library:
    return add_library(api.services, deneme_pdf, isg_pdf)
