"""F4.2: sohbet uçları ve soru-cevap akışı (SSE), istemci kopması dahil."""

import asyncio
import json
import time
from contextlib import suppress
from typing import Any

from api_support import ApiEnv, Library, parse_sse
from fastapi import FastAPI

from app.api.sse import stream_from_thread
from app.core.errors import OllamaUnavailableError


def _create(api: ApiEnv, **body: Any) -> dict[str, Any]:
    response = api.client.post("/api/conversations", json=body)
    assert response.status_code == 201, response.text
    return dict(response.json())


def _ask(api: ApiEnv, conversation_id: str, **body: Any) -> list[tuple[str, dict[str, Any]]]:
    response = api.client.post(f"/api/conversations/{conversation_id}/messages", json=body)
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/event-stream")
    return parse_sse(response.text)


# ---------------------------------------------------------------- CRUD


def test_sohbet_olustur_listele_guncelle_sil(api: ApiEnv, library: Library) -> None:
    created = _create(api, scope=[library.isg])
    assert created["model_id"] == "ministral-3b"
    assert created["title"] == "Yeni sohbet"
    assert [c["id"] for c in api.client.get("/api/conversations").json()] == [created["id"]]

    patched = api.client.patch(
        f"/api/conversations/{created['id']}",
        json={"title": "  İSG risk  ", "model_id": "ministral-8b"},
    ).json()
    assert patched["title"] == "İSG risk"
    assert patched["model_id"] == "ministral-8b"
    assert patched["scope"] == [library.isg]  # verilmeyen alan değişmez

    blank = api.client.patch(f"/api/conversations/{created['id']}", json={"title": "  "})
    assert blank.json()["code"] == "VALIDATION_ERROR"

    assert api.client.delete(f"/api/conversations/{created['id']}").status_code == 204
    gone = api.client.get(f"/api/conversations/{created['id']}")
    assert gone.status_code == 404
    assert gone.json()["code"] == "CONVERSATION_NOT_FOUND"


def test_sohbet_olusturmada_dogrulama(api: ApiEnv) -> None:
    assert _create(api)["scope"] == []  # kapsamsız = genel sohbet
    bad_doc = api.client.post("/api/conversations", json={"scope": ["0123456789abcdef"]})
    assert bad_doc.json()["code"] == "DOCUMENT_NOT_FOUND"
    bad_model = api.client.post("/api/conversations", json={"model_id": "yok"})
    assert bad_model.json()["code"] == "MODEL_UNAVAILABLE"


# ---------------------------------------------------------------- soru-cevap akışı


def test_soru_cevap_akisi_ve_kayit(api: ApiEnv, library: Library) -> None:
    conversation = _create(api, scope=[library.deneme])
    events = _ask(api, conversation["id"], content="Risk ne demektir?")
    names = [name for name, _ in events]
    assert names[:2] == ["status", "meta"]  # "Belgeler aranıyor…" → kaynaklar
    assert names[2:-1] == ["token"] * 4
    assert names[-1] == "done"
    meta, done = events[1][1], events[-1][1]
    assert meta["type"] == "meta"
    assert meta["prompt_version"] == "rag_chat@v1"
    assert 1 <= len(meta["sources"]) <= 4
    assert done["status"] == "answered"
    assert done["citations"] == [1]
    assert done["metrics"]["ttft_ms"] is not None
    assert api.models.touched == 1

    detail = api.client.get(f"/api/conversations/{conversation['id']}").json()
    assert detail["title"] == "Risk ne demektir?"
    user, answer = detail["messages"]
    assert (user["role"], answer["role"]) == ("user", "assistant")
    assert answer["content"] == "Risk, zarar olasılığıdır [1]."
    assert answer["id"] == done["message_id"]
    assert answer["sources"][0]["n"] == 1


def test_bilge_durum_olayi_ve_kapsam_guncelleme(api: ApiEnv, library: Library) -> None:
    conversation = _create(api)
    events = _ask(
        api, conversation["id"], content="Risk nedir?", model_id="bilge-9b", scope=[library.isg]
    )
    names = [name for name, _ in events]
    assert names[:3] == ["status", "status", "meta"]
    assert events[0][1]["message"] == "BİLGE yükleniyor…"
    assert events[2][1]["prompt_version"] == "rag_base@v1"
    after = api.client.get(f"/api/conversations/{conversation['id']}").json()
    assert after["scope"] == [library.isg]
    assert after["model_id"] == "bilge-9b"


def test_model_hatasi_error_olayi_olarak_gelir(api: ApiEnv) -> None:
    conversation = _create(api)
    api.models.fail = OllamaUnavailableError()
    events = _ask(api, conversation["id"], content="Merhaba")
    name, data = events[-1]
    assert name == "error"
    assert data["code"] == "OLLAMA_UNAVAILABLE"
    assert "Ollama çalışmıyor" in data["message"]
    saved = api.client.get(f"/api/conversations/{conversation['id']}").json()["messages"]
    assert saved[-1]["status"] == "error"


def test_akis_oncesi_dogrulama_json_doner(api: ApiEnv) -> None:
    missing = api.client.post("/api/conversations/yok/messages", json={"content": "x"})
    assert missing.status_code == 404
    assert missing.json()["code"] == "CONVERSATION_NOT_FOUND"
    conversation = _create(api)
    url = f"/api/conversations/{conversation['id']}/messages"
    assert api.client.post(url, json={"content": "   "}).json()["code"] == "VALIDATION_ERROR"
    bad_scope = api.client.post(url, json={"content": "x", "scope": ["0123456789abcdef"]})
    assert bad_scope.status_code == 404


def test_markdown_disa_aktarim(api: ApiEnv, library: Library) -> None:
    conversation = _create(api, scope=[library.deneme])
    _ask(api, conversation["id"], content="Risk ne demektir?")
    response = api.client.get(f"/api/conversations/{conversation['id']}/export")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/markdown")
    assert "filename*=UTF-8''Risk%20ne%20demektir.md" in response.headers["content-disposition"]
    text = response.text
    assert text.startswith("# Risk ne demektir?")
    assert "## Cevap (Ministral 3B · hızlı)" in text
    assert "> Kaynaklar: deneme.pdf s." in text


# ---------------------------------------------------------------- istemci kopması


async def _stream_and_disconnect(
    app: FastAPI, path: str, payload: dict[str, Any], after_tokens: int, spec_version: str
) -> int:
    """Uygulamayı ham ASGI ile çağırır; `after_tokens` token gelince istemci kopar.

    spec 2.3: Starlette kopmayı `http.disconnect` mesajıyla öğrenir (görev iptali).
    spec 2.4: kopma bir sonraki `send`'de OSError olarak görünür (uvicorn'un yeni yolu).
    """
    body = json.dumps(payload).encode()
    sent_request = False
    gone = asyncio.Event()
    tokens = 0

    async def receive() -> dict[str, Any]:
        nonlocal sent_request
        if not sent_request:
            sent_request = True
            return {"type": "http.request", "body": body, "more_body": False}
        await gone.wait()
        return {"type": "http.disconnect"}

    async def send(message: dict[str, Any]) -> None:
        nonlocal tokens
        if gone.is_set() and spec_version == "2.4":
            raise OSError("istemci koptu")
        if message["type"] == "http.response.body":
            tokens += message.get("body", b"").count(b"event: token")
            if tokens >= after_tokens:
                gone.set()

    scope = {
        "type": "http",
        "asgi": {"version": "3.0", "spec_version": spec_version},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "root_path": "",
        "headers": [
            (b"content-type", b"application/json"),
            (b"content-length", str(len(body)).encode()),
        ],
        "client": ("127.0.0.1", 50000),
        "server": ("testserver", 80),
    }
    with suppress(Exception):
        await app(scope, receive, send)  # type: ignore[arg-type]
    return tokens


def _wait_for_answer(api: ApiEnv, conversation_id: str) -> dict[str, Any]:
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        messages = api.services.conversations.messages(conversation_id)
        if messages and messages[-1].role == "assistant":
            return {"status": messages[-1].status, "content": messages[-1].content}
        time.sleep(0.02)
    raise AssertionError("cevap kaydedilmedi")


def _check_disconnect(api: ApiEnv, spec_version: str) -> None:
    api.models.provider.tokens = [f"t{i} " for i in range(300)]
    api.models.provider.delay = 0.005
    conversation = _create(api)
    path = f"/api/conversations/{conversation['id']}/messages"
    asyncio.run(_stream_and_disconnect(api.app, path, {"content": "Uzun anlat"}, 5, spec_version))
    saved = _wait_for_answer(api, conversation["id"])
    assert saved["status"] == "stopped"
    assert api.models.provider.cancelled.is_set()
    assert 5 <= len(saved["content"].split()) < 300  # yarım cevap kaydedildi


def test_istemci_koparsa_uretim_durur_gorev_iptali(api: ApiEnv) -> None:
    _check_disconnect(api, "2.3")


def test_istemci_koparsa_uretim_durur_send_hatasi(api: ApiEnv) -> None:
    _check_disconnect(api, "2.4")


def test_uzun_beklemede_keep_alive_gelir() -> None:
    def slow(_cancel: Any) -> Any:
        time.sleep(0.15)
        yield "olay"

    async def collect() -> list[object]:
        return [item async for item in stream_from_thread(slow, keepalive=0.05)]

    items = asyncio.run(collect())
    assert items[0] is None  # canlı tutma
    assert items[-1] == "olay"
