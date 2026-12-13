"""F10.3: çok biçimli yükleme uçları, biçim listesi, orijinal dosya."""

import time
from typing import Any

from api_support import ApiEnv
from doc_samples import make_docx, make_pptx


def _upload(api: ApiEnv, name: str, data: bytes) -> dict[str, Any]:
    response = api.client.post("/api/documents", files=[("files", (name, data, "x/y"))])
    assert response.status_code == 202
    job: dict[str, Any] = response.json()[0]
    deadline = time.monotonic() + 30
    while job["status"] not in ("done", "failed") and time.monotonic() < deadline:
        time.sleep(0.05)
        job = api.client.get(f"/api/jobs/{job['id']}").json()
    return job


def test_bicim_listesi(api: ApiEnv) -> None:
    body = api.client.get("/api/documents/formats").json()
    assert {".pdf", ".docx", ".pptx", ".xlsx", ".csv", ".txt", ".png", ".doc"} <= set(
        body["extensions"]
    )
    assert body["ocr"] is False  # testlerde OCR kapalı (conftest)
    assert body["legacy"] is False


def test_word_yuklenir_onizleme_ve_orijinal_inilir(api: ApiEnv) -> None:
    data = make_docx()
    job = _upload(api, "yönetmelik.docx", data)
    assert job["status"] == "done", job
    doc = api.client.get(f"/api/documents/{job['document_id']}").json()
    assert (doc["kind"], doc["extension"], doc["unit"], doc["ocr_pages"]) == (
        "docx",
        ".docx",
        "sayfa",
        0,
    )
    preview = api.client.get(f"/api/documents/{doc['id']}/file")
    assert preview.headers["content-type"] == "application/pdf"
    assert preview.content.startswith(b"%PDF")
    original = api.client.get(f"/api/documents/{doc['id']}/original")
    assert original.content == data
    assert "attachment" in original.headers["content-disposition"]
    assert "wordprocessingml" in original.headers["content-type"]


def test_sunumun_birimi_slayt(api: ApiEnv) -> None:
    job = _upload(api, "sunum.pptx", make_pptx())
    doc = api.client.get(f"/api/documents/{job['document_id']}").json()
    assert (doc["kind"], doc["unit"], doc["page_count"]) == ("pptx", "slayt", 2)
    pages = api.client.get(f"/api/documents/{doc['id']}/pages").json()
    assert "Konuşmacı notu" in pages[0]["text"]


def test_desteklenmeyen_ve_ocr_gerektiren_dosya(api: ApiEnv) -> None:
    zipped = _upload(api, "arsiv.zip", b"PK\x03\x04")
    assert (zipped["status"], zipped["error_code"]) == ("failed", "UNSUPPORTED_FILE")
    assert "Word (.docx)" in zipped["message"]
    image = _upload(api, "tarama.png", b"\x89PNG\r\n\x1a\n")
    assert (image["status"], image["error_code"]) == ("failed", "OCR_UNAVAILABLE")
    assert "setup-ocr.ps1" in image["message"]
