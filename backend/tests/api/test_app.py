"""F4.1: uygulama fabrikası, yaşam döngüsü, hata biçimi, OpenAPI, sağlık kontrolü."""

from api_support import ApiEnv, FakeEmbedder, FakeModels
from fastapi import APIRouter
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.errors import PdfEncryptedError
from app.main import create_app
from app.services.container import Services, build_services


def test_openapi_ve_docs_aciliyor(api: ApiEnv) -> None:
    docs = api.client.get("/docs")
    assert docs.status_code == 200
    assert "swagger" in docs.text.lower()
    spec = api.client.get("/openapi.json").json()
    assert spec["info"]["title"] == "Akıllı Doküman Analizi API"
    operation = spec["paths"]["/api/health"]["get"]
    assert operation["operationId"] == "health"  # frontend tiplerinde okunur ad
    assert "ErrorOut" in spec["components"]["schemas"]
    # SSE olay şemaları da belgede (frontend tipleri için)
    for name in ("MetaEventData", "TokenEventData", "DoneEventData", "ErrorEventData"):
        assert name in spec["components"]["schemas"]
    stream = spec["paths"]["/api/conversations/{conversation_id}/messages"]["post"]
    assert "text/event-stream" in stream["responses"]["200"]["content"]
    assert stream["operationId"] == "send_message"


def test_saglik_kontrolu(api: ApiEnv) -> None:
    body = api.client.get("/api/health").json()
    assert body["status"] == "ok"
    assert body["database"] is True
    assert body["ollama"] is True
    assert body["llama_server"] == "stopped"
    assert body["document_count"] == 0
    assert body["index_current"] is True


def test_ollama_kapaliysa_saglik_degraded(api: ApiEnv) -> None:
    api.models.ollama_up = False
    api.models.bilge_installed = False
    body = api.client.get("/api/health").json()
    assert body["status"] == "degraded"
    assert body["ollama"] is False
    assert body["llama_server"] == "missing"


def test_olmayan_adres_turkce_hata_bicimiyle_doner(api: ApiEnv) -> None:
    response = api.client.get("/api/yok-boyle-bir-sey")
    assert response.status_code == 404
    body = response.json()
    assert body["code"] == "NOT_FOUND"
    assert set(body) == {"code", "message", "detail"}


def _app_with_test_routes(settings: Settings, models: FakeModels) -> TestClient:
    def factory(config: Settings) -> Services:
        return build_services(config, embedder=FakeEmbedder(), models=models)

    app = create_app(settings, services_factory=factory, configure_logs=False)
    router = APIRouter()

    @router.get("/api/_test/app-error")
    def app_error() -> None:
        raise PdfEncryptedError(detail="teknik")

    @router.get("/api/_test/crash")
    def crash() -> None:
        raise RuntimeError("gizli ayrıntı")

    @router.get("/api/_test/number")
    def number(value: int) -> int:
        return value

    app.include_router(router)
    return TestClient(app, raise_server_exceptions=False)


def test_uygulama_hatasi_json_e_cevrilir(settings: Settings, fake_models: FakeModels) -> None:
    with _app_with_test_routes(settings, fake_models) as client:
        response = client.get("/api/_test/app-error")
        assert response.status_code == 422
        assert response.json() == {
            "code": "PDF_ENCRYPTED",
            "message": PdfEncryptedError().user_message,
            "detail": "teknik",
        }

        crash = client.get("/api/_test/crash")
        assert crash.status_code == 500
        assert crash.json()["code"] == "INTERNAL_ERROR"
        assert "gizli" not in crash.text  # teknik ayrıntı yanıta değil günlüğe

        invalid = client.get("/api/_test/number", params={"value": "abc"})
        assert invalid.status_code == 422
        assert invalid.json()["code"] == "VALIDATION_ERROR"
        assert "value" in invalid.json()["detail"]


def test_kapanista_model_yoneticisi_kapatilir(settings: Settings, fake_models: FakeModels) -> None:
    with _app_with_test_routes(settings, fake_models) as client:
        assert client.get("/api/health").status_code == 200
    assert fake_models.shut_down is True


def test_acilista_yarim_dokuman_temizlenir(settings: Settings, fake_models: FakeModels) -> None:
    services = build_services(settings, embedder=FakeEmbedder(), models=fake_models)
    services.ingestion.documents.create("0123456789abcdef", "yarim.pdf", 10)
    services.close()
    with _app_with_test_routes(settings, fake_models) as client:
        assert client.get("/api/health").json()["document_count"] == 0
    check = build_services(settings, embedder=FakeEmbedder(), models=fake_models)
    assert check.ingestion.documents.get("0123456789abcdef") is None
    check.close()


def test_cors_gelistirme_kaynagina_izin_verir(api: ApiEnv) -> None:
    response = api.client.options(
        "/api/health",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"},
    )
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_acilista_isinma(settings: Settings, fake_models: FakeModels) -> None:
    """F11.2: açılışta varsayılan sohbet modeli ısıtılır; ayar kapalıysa dokunulmaz."""
    import time

    on = settings.model_copy(update={"warmup_on_start": True})
    services = build_services(on, embedder=FakeEmbedder(), models=fake_models)
    services.start()
    for _ in range(100):
        if fake_models.activated:
            break
        time.sleep(0.02)
    services.close()
    assert fake_models.activated == [on.default_model]

    quiet = FakeModels()
    services = build_services(settings, embedder=FakeEmbedder(), models=quiet)
    services.start()
    services.close()
    assert quiet.activated == []
