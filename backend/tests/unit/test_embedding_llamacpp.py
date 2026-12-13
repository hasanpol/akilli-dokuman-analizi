"""llama.cpp embedder (F11): sahte yerel HTTP sunucusuyla, gerçek llama-server gerekmez."""

import json
import math
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import pytest

from app.core.config import Settings
from app.core.errors import EmbeddingUnavailableError
from app.rag.embedding import build_embedder
from app.rag.embedding.llamacpp import LlamaCppEmbedder

REQUESTS: list[list[str]] = []


class Handler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:  # noqa: N802 - http.server adı
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        REQUESTS.append(body["input"])
        # Sıra karışık döner: istemci "index"e göre sıralamalı. Vektör [uzunluk, 3] (birim değil).
        data = [
            {"index": i, "embedding": [float(len(t)), 3.0]} for i, t in enumerate(body["input"])
        ]
        payload = json.dumps({"data": list(reversed(data))}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args: Any) -> None:
        return None


@pytest.fixture
def server() -> Iterator[str]:
    REQUESTS.clear()
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()


def test_paketler_paralel_gider_sira_korunur(server: str) -> None:
    texts = [("x" * (i + 1)) for i in range(10)]
    vectors = LlamaCppEmbedder(server, batch_size=3, workers=4).embed_documents(texts)
    assert sorted(len(r) for r in REQUESTS) == [1, 3, 3, 3]
    assert len(vectors) == 10
    for i, vector in enumerate(vectors):
        norm = math.hypot(i + 1, 3.0)
        assert vector == pytest.approx([(i + 1) / norm, 3.0 / norm])  # sıra ve birim uzunluk


def test_onekler(server: str) -> None:
    embedder = LlamaCppEmbedder(server, query_prefix="q: ", document_prefix="d: ")
    embedder.embed_query("soru")
    embedder.embed_documents(["metin"])
    assert REQUESTS == [["q: soru"], ["d: metin"]]
    assert embedder.name == "llamacpp:embeddinggemma-bf16|q='q: '|d='d: '"


def test_bos_liste(server: str) -> None:
    assert LlamaCppEmbedder(server).embed_documents([]) == []
    assert REQUESTS == []


def test_sunucu_yoksa_turkce_hata() -> None:
    embedder = LlamaCppEmbedder("http://127.0.0.1:9", timeout=2)
    with pytest.raises(EmbeddingUnavailableError):
        embedder.embed_query("soru")


def test_ayarlardan_kurulur(settings: Settings) -> None:
    chosen = settings.model_copy(
        update={"embedding_backend": "llamacpp", "embedding_server_url": "http://h:1/"}
    )
    embedder = build_embedder(chosen)
    assert isinstance(embedder, LlamaCppEmbedder)
    assert embedder.url == "http://h:1"
    with pytest.raises(ValueError):
        build_embedder(settings.model_copy(update={"embedding_backend": "yok"}))
