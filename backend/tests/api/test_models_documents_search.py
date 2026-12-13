"""F4.2: model, doküman ve Laboratuvar arama uçları."""

from api_support import ApiEnv, Library

from app.core.errors import ModelStartError

# ---------------------------------------------------------------- modeller


def test_model_listesi_uc_modeli_doner(api: ApiEnv) -> None:
    body = api.client.get("/api/models").json()
    assert [m["id"] for m in body] == ["ministral-3b", "ministral-8b", "bilge-9b"]
    assert {m["state"] for m in body} == {"ready"}
    assert body[2]["family"] == "base"
    assert "bilge.gov.tr" in body[2]["note"]


def test_model_etkinlestirme(api: ApiEnv) -> None:
    response = api.client.post("/api/models/ministral-8b/activate")
    assert response.status_code == 200
    assert response.json()["loaded"] is True
    assert api.models.activated == ["ministral-8b"]
    assert api.models.touched == 1


def test_bilinmeyen_model_ve_baslatma_hatasi(api: ApiEnv) -> None:
    unknown = api.client.post("/api/models/gpt-9/activate")
    assert unknown.status_code == 503
    assert unknown.json()["code"] == "MODEL_UNAVAILABLE"

    api.models.fail = ModelStartError(detail="çöktü")
    failed = api.client.post("/api/models/bilge-9b/activate")
    assert failed.status_code == 503
    assert failed.json()["code"] == "MODEL_START_FAILED"


# ---------------------------------------------------------------- dokümanlar


def test_dokuman_listesi_ve_ayrinti(api: ApiEnv, library: Library) -> None:
    listed = api.client.get("/api/documents").json()
    assert {d["filename"] for d in listed} == {"deneme.pdf", "isg_kanunu_6331.pdf"}
    assert all(d["stale"] is False for d in listed)

    detail = api.client.get(f"/api/documents/{library.deneme}").json()
    assert detail["chunk_count"] == 18
    assert detail["status"] == "ready"


def test_sayfalar_parcalar_ve_pdf_dosyasi(api: ApiEnv, library: Library, deneme_pdf: bytes) -> None:
    pages = api.client.get(f"/api/documents/{library.deneme}/pages").json()
    assert pages[0]["number"] == 1
    assert pages[0]["text"].strip()

    chunks = api.client.get(f"/api/documents/{library.deneme}/chunks").json()
    assert len(chunks) == 18
    assert [c["chunk_index"] for c in chunks] == list(range(1, 19))

    pdf = api.client.get(f"/api/documents/{library.deneme}/file")
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.headers["content-disposition"].startswith("inline")
    assert pdf.content == deneme_pdf


def test_ilk_sayfa_kucuk_resmi(api: ApiEnv, library: Library) -> None:
    """F12.5: doküman kartının küçük resmi PNG; bir kez üretilir, silmeyle birlikte gider."""
    first = api.client.get(f"/api/documents/{library.deneme}/thumbnail")
    assert first.status_code == 200
    assert first.headers["content-type"] == "image/png"
    assert first.content[:8] == b"\x89PNG\r\n\x1a\n"
    assert "max-age" in first.headers["cache-control"]
    again = api.client.get(f"/api/documents/{library.deneme}/thumbnail")
    assert again.content == first.content
    assert api.client.delete(f"/api/documents/{library.deneme}").status_code == 204
    assert api.client.get(f"/api/documents/{library.deneme}/thumbnail").status_code == 404


def test_dokuman_silme_kapsamdan_da_cikarir(api: ApiEnv, library: Library) -> None:
    conversation = api.client.post(
        "/api/conversations", json={"scope": [library.deneme, library.isg]}
    ).json()
    assert api.client.delete(f"/api/documents/{library.deneme}").status_code == 204
    assert api.client.get(f"/api/documents/{library.deneme}").status_code == 404
    after = api.client.get(f"/api/conversations/{conversation['id']}").json()
    assert after["scope"] == [library.isg]


def test_olmayan_dokuman_404(api: ApiEnv) -> None:
    for path in ("", "/pages", "/chunks", "/file", "/thumbnail"):
        response = api.client.get(f"/api/documents/0123456789abcdef{path}")
        assert response.status_code == 404, path
        assert response.json()["code"] == "DOCUMENT_NOT_FOUND"
    assert api.client.delete("/api/documents/../../etc").status_code == 404


# ---------------------------------------------------------------- Laboratuvar


def test_arama_uc_yontemi_ve_istem_onizlemesini_doner(api: ApiEnv, library: Library) -> None:
    response = api.client.post("/api/search", json={"query": "İş kazası nedir?", "k": 4})
    assert response.status_code == 200
    body = response.json()
    assert [r["method"] for r in body["results"]] == ["dense", "bm25", "hybrid"]
    assert body["active_method"] == "dense"
    assert [r["active"] for r in body["results"]] == [True, False, False]
    for result in body["results"]:
        assert [h["rank"] for h in result["hits"]] == list(range(1, len(result["hits"]) + 1))
    # BM25 kelime eşleşmesi (5 harf kök "kazas"): "kaza" geçen bir parça en üstte
    assert "kaza" in body["results"][1]["hits"][0]["text"].lower()
    assert 1 <= len(body["sources"]) <= 4
    assert body["prompt_version"] == "rag_chat@v1"
    assert [m["role"] for m in body["prompt_messages"]] == ["system", "user"]
    assert body["prompt_text"] == ""
    assert body["prompt_tokens_estimate"] > 0


def test_arama_bilge_icin_duz_istem_ve_kapsam(api: ApiEnv, library: Library) -> None:
    body = api.client.post(
        "/api/search",
        json={"query": "Risk ne demektir?", "model_id": "bilge-9b", "scope": [library.deneme]},
    ).json()
    assert body["prompt_version"] == "rag_base@v1"
    assert body["prompt_messages"] == []
    assert "### Soru" in body["prompt_text"]
    hits = [h for r in body["results"] for h in r["hits"]]
    assert {h["document_id"] for h in hits} == {library.deneme}


def test_arama_dogrulama(api: ApiEnv, library: Library) -> None:
    assert api.client.post("/api/search", json={"query": ""}).json()["code"] == "VALIDATION_ERROR"
    missing = api.client.post("/api/search", json={"query": "x", "scope": ["0123456789abcdef"]})
    assert missing.status_code == 404
