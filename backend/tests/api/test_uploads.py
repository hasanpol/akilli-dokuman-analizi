"""F4.3: çoklu yükleme, sıralı tek işçi, ilerleme akışı, uç durumlar."""

import threading
import time
from pathlib import Path
from typing import Any

import pytest
from api_support import ApiEnv, FakeEmbedder, FakeModels, parse_sse
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.services.container import Services, build_services
from app.services.ingestion import IngestionService


def _pdf(name: str, data: bytes) -> tuple[str, tuple[str, bytes, str]]:
    return ("files", (name, data, "application/pdf"))


def _wait_all(api: ApiEnv, job_ids: list[str], timeout: float = 30) -> list[dict[str, Any]]:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        jobs = [api.client.get(f"/api/jobs/{j}").json() for j in job_ids]
        if all(j["status"] in ("done", "failed") for j in jobs):
            return jobs
        time.sleep(0.05)
    raise AssertionError("işler bitmedi")


def test_coklu_yukleme_sirali_islenir_ve_ilerleme_dogru(
    api: ApiEnv,
    deneme_pdf: bytes,
    isg_pdf: bytes,
    edge_case_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # İşçinin aynı anda tek PDF işlediğini ve sırayı ölçmek için ingest'i sarmala.
    original = IngestionService.ingest
    order: list[str] = []
    running = {"now": 0, "max": 0}
    lock = threading.Lock()

    def spy(self: IngestionService, data: bytes, filename: str, progress: Any = None) -> Any:
        with lock:
            running["now"] += 1
            running["max"] = max(running["max"], running["now"])
            order.append(filename)
        try:
            time.sleep(0.05)  # işler üst üste binecek kadar süre
            return original(self, data, filename, progress)
        finally:
            with lock:
                running["now"] -= 1

    monkeypatch.setattr(IngestionService, "ingest", spy)

    files = [
        _pdf("deneme.pdf", deneme_pdf),
        _pdf("bozuk.pdf", (edge_case_dir / "bozuk.pdf").read_bytes()),
        ("files", ("arsiv.zip", b"PK\x03\x04", "application/zip")),
        _pdf("sifreli.pdf", (edge_case_dir / "sifreli.pdf").read_bytes()),
        _pdf("isg_kanunu_6331.pdf", isg_pdf),
    ]
    response = api.client.post("/api/documents", files=files)
    assert response.status_code == 202
    submitted = response.json()
    assert [j["filename"] for j in submitted] == [
        "deneme.pdf",
        "bozuk.pdf",
        "arsiv.zip",
        "sifreli.pdf",
        "isg_kanunu_6331.pdf",
    ]
    assert submitted[2]["status"] == "failed"  # desteklenmeyen dosya kuyruğa girmez
    assert submitted[2]["error_code"] == "UNSUPPORTED_FILE"

    # Son işin ilerleme akışı: değerler artan sırada, sonunda done + doküman bilgisi.
    stream = api.client.get(f"/api/jobs/{submitted[-1]['id']}/events")
    events = parse_sse(stream.text)
    names = [name for name, _ in events]
    assert names[-1] == "done"
    assert set(names[:-1]) <= {"progress"}
    ratios = [data["job"]["progress"] for _, data in events]
    assert ratios == sorted(ratios)
    assert events[-1][1]["document"]["chunk_count"] == 168
    assert events[-1][1]["job"]["progress"] == 1.0

    jobs = _wait_all(api, [j["id"] for j in submitted])
    assert [j["status"] for j in jobs] == ["done", "failed", "failed", "failed", "done"]
    assert jobs[1]["error_code"] == "PDF_UNREADABLE"
    assert jobs[3]["error_code"] == "PDF_ENCRYPTED"
    assert "parolalı" in jobs[3]["message"]
    assert order == ["deneme.pdf", "bozuk.pdf", "sifreli.pdf", "isg_kanunu_6331.pdf"]
    assert running["max"] == 1  # tek işçi
    finished = [j["finished_at"] for j in jobs if j["filename"] != "arsiv.zip"]
    assert finished == sorted(finished)

    listed = api.client.get("/api/documents").json()
    assert {d["filename"] for d in listed} == {"deneme.pdf", "isg_kanunu_6331.pdf"}
    assert len(api.client.get("/api/jobs").json()) == 5


def test_ayni_dosya_ikinci_kez_yuklenemez(api: ApiEnv, deneme_pdf: bytes) -> None:
    first = api.client.post("/api/documents", files=[_pdf("deneme.pdf", deneme_pdf)]).json()
    _wait_all(api, [first[0]["id"]])
    second = api.client.post("/api/documents", files=[_pdf("kopya.pdf", deneme_pdf)]).json()
    events = parse_sse(api.client.get(f"/api/jobs/{second[0]['id']}/events").text)
    name, data = events[-1]
    assert name == "failed"
    assert data["code"] == "DOCUMENT_EXISTS"
    assert data["job"]["document_id"] == first[0]["document_id"]


def test_bitmis_isin_akisi_tek_olay_ve_olmayan_is(api: ApiEnv, deneme_pdf: bytes) -> None:
    job = api.client.post("/api/documents", files=[_pdf("deneme.pdf", deneme_pdf)]).json()[0]
    _wait_all(api, [job["id"]])
    events = parse_sse(api.client.get(f"/api/jobs/{job['id']}/events").text)
    assert [name for name, _ in events] == ["done"]
    missing = api.client.get("/api/jobs/yok/events")
    assert missing.status_code == 404
    assert missing.json()["code"] == "JOB_NOT_FOUND"


def test_buyuk_ve_sahte_pdf_reddedilir(api: ApiEnv, deneme_pdf: bytes) -> None:
    fake = api.client.post("/api/documents", files=[_pdf("sahte.pdf", b"<html>degil</html>")])
    assert _wait_all(api, [fake.json()[0]["id"]])[0]["error_code"] == "PDF_UNREADABLE"
    api.services.settings.max_upload_mb = 0
    big = api.client.post("/api/documents", files=[_pdf("deneme.pdf", deneme_pdf)]).json()[0]
    assert big["status"] == "failed"
    assert big["error_code"] == "FILE_TOO_LARGE"


def test_dosyasiz_istek_dogrulama_hatasi(api: ApiEnv) -> None:
    response = api.client.post("/api/documents")
    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"


def test_kapanista_yarim_kalan_is_acilista_basarisiz_sayilir(
    settings: Settings, fake_models: FakeModels
) -> None:
    services = build_services(settings, embedder=FakeEmbedder(), models=fake_models)
    job = services.jobs.jobs.create("yarim.pdf")  # sırada kalmış (bayt bellekte kaybolmuş)
    services.close()

    def factory(config: Settings) -> Services:
        return build_services(config, embedder=FakeEmbedder(), models=fake_models)

    app = create_app(settings, services_factory=factory, configure_logs=False)
    with TestClient(app) as client:
        body = client.get(f"/api/jobs/{job.id}").json()
    assert body["status"] == "failed"
    assert body["error_code"] == "JOB_INTERRUPTED"
    assert body["finished_at"] is not None


def test_dokuman_silinince_yukleme_kayitlari_da_gider(api: ApiEnv, deneme_pdf: bytes) -> None:
    job = api.client.post("/api/documents", files=[_pdf("deneme.pdf", deneme_pdf)]).json()[0]
    done = _wait_all(api, [job["id"]])[0]
    copy = api.client.post("/api/documents", files=[_pdf("kopya.pdf", deneme_pdf)]).json()[0]
    _wait_all(api, [copy["id"]])  # aynı dosya: DOCUMENT_EXISTS ile başarısız, aynı doküman kimliği
    assert len(api.client.get("/api/jobs").json()) == 2

    assert api.client.delete(f"/api/documents/{done['document_id']}").status_code == 204
    assert api.client.get("/api/jobs").json() == []
    assert api.client.get(f"/api/jobs/{job['id']}").json()["code"] == "JOB_NOT_FOUND"
