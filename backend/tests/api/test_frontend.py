"""F9.1: üretim modunda derlenmiş frontend'in API ile aynı porttan sunulması."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from api_support import FakeEmbedder, FakeModels
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.services.container import Services, build_services

INDEX = "<!doctype html><html lang='tr'><div id='root'></div></html>"


def _client(settings: Settings) -> TestClient:
    def factory(config: Settings) -> Services:
        return build_services(config, embedder=FakeEmbedder(), models=FakeModels())

    app = create_app(settings, services_factory=factory, configure_logs=False)
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def dist(tmp_path: Path) -> Path:
    """Sahte `npm run build` çıktısı."""
    folder = tmp_path / "dist"
    (folder / "assets").mkdir(parents=True)
    (folder / "index.html").write_text(INDEX, encoding="utf-8")
    (folder / "assets" / "index-abc123.js").write_text("console.log('ada')", encoding="utf-8")
    (folder / "favicon.svg").write_text("<svg/>", encoding="utf-8")
    (tmp_path / "gizli.txt").write_text("dist dışında", encoding="utf-8")
    return folder


@pytest.fixture
def client(settings: Settings, dist: Path) -> Iterator[TestClient]:
    settings.frontend_dist = dist
    with _client(settings) as c:
        yield c


def test_kok_adres_index_html_doner(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "id='root'" in response.text
    assert response.headers["cache-control"] == "no-cache"


@pytest.mark.parametrize("path", ["/chat", "/chat/12", "/documents/abc", "/lab"])
def test_derin_baglanti_ve_yenileme_index_html_doner(client: TestClient, path: str) -> None:
    response = client.get(path)
    assert response.status_code == 200
    assert "id='root'" in response.text


def test_paket_dosyasi_uzun_onbellekle_sunulur(client: TestClient) -> None:
    response = client.get("/assets/index-abc123.js")
    assert response.status_code == 200
    assert response.text == "console.log('ada')"
    assert "immutable" in response.headers["cache-control"]


def test_dist_kokundeki_dosya_sunulur(client: TestClient) -> None:
    response = client.get("/favicon.svg")
    assert response.text == "<svg/>"
    # Adı değişmeden yenilenen logo tarayıcı önbelleğinde eski kalmamalı.
    assert response.headers["cache-control"] == "no-cache"


def test_olmayan_uzantili_dosya_404(client: TestClient) -> None:
    assert client.get("/eski-paket.js").status_code == 404
    assert client.get("/assets/yok.js").status_code == 404


def test_api_adresleri_frontend_e_dusmez(client: TestClient) -> None:
    assert client.get("/api/health").json()["status"] == "ok"
    response = client.get("/api/yok-boyle-bir-sey")
    assert response.status_code == 404
    assert response.json()["code"] == "NOT_FOUND"
    assert client.get("/openapi.json").json()["info"]["title"]
    assert client.get("/docs").status_code == 200


def test_dist_disina_cikilamaz(client: TestClient) -> None:
    response = client.get("/..%2Fgizli.txt")
    assert "dist dışında" not in response.text


def test_dist_yoksa_yalniz_api(settings: Settings, tmp_path: Path) -> None:
    settings.frontend_dist = tmp_path / "olmayan"
    with _client(settings) as c:
        assert c.get("/").status_code == 404
        assert c.get("/api/health").status_code == 200
