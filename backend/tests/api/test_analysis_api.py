"""F10.6: doküman analizi uçları (GET saklı rapor, POST SSE akışı)."""

from api_support import ApiEnv, Library, parse_sse


def test_analiz_akisi_ve_onbellek(api: ApiEnv, library: Library) -> None:
    url = f"/api/documents/{library.deneme}/analysis"
    assert api.client.get(url).json() is None
    document_url = f"/api/documents/{library.deneme}"
    assert api.client.get(document_url).json()["analysis_state"] == "none"

    response = api.client.post(url, json={})
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    events = parse_sse(response.text)
    names = [name for name, _ in events]
    assert names[0] == "status" and names[-1] == "done"
    assert "token" in names
    assert all(0.0 <= data["ratio"] <= 1.0 for name, data in events if name == "status")
    done = events[-1][1]
    assert done["cached"] is False
    assert done["analysis"]["document_id"] == library.deneme
    assert done["analysis"]["prompt_version"] == "doc_report@v1"

    saved = api.client.get(url).json()
    assert saved["content"] == done["analysis"]["content"]
    assert api.client.get(document_url).json()["analysis_state"] == "ready"  # F11.5

    # İkinci istek saklı raporu döner; force yeniden üretir
    again = parse_sse(api.client.post(url, json={}).text)
    assert [n for n, _ in again] == ["done"] and again[0][1]["cached"] is True
    forced = parse_sse(api.client.post(url, json={"force": True}).text)
    assert forced[-1][1]["cached"] is False


def test_analiz_bilinmeyen_dokuman_404(api: ApiEnv) -> None:
    assert api.client.get("/api/documents/yok/analysis").status_code == 404
    response = api.client.post("/api/documents/yok/analysis", json={})
    assert response.status_code == 404
    assert response.json()["code"] == "DOCUMENT_NOT_FOUND"


def test_analiz_bilinmeyen_model(api: ApiEnv, library: Library) -> None:
    response = api.client.post(
        f"/api/documents/{library.deneme}/analysis", json={"model_id": "uydurma"}
    )
    assert response.json()["code"] == "MODEL_UNAVAILABLE"  # sohbet ucuyla aynı (akış açılmaz)


def test_dokuman_silinince_analiz_gider(api: ApiEnv, library: Library) -> None:
    url = f"/api/documents/{library.deneme}/analysis"
    parse_sse(api.client.post(url, json={}).text)
    assert api.client.delete(f"/api/documents/{library.deneme}").status_code == 204
    assert api.services.analysis.analyses.get(library.deneme) is None
