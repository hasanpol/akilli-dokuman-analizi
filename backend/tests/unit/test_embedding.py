"""Embedder birim testleri: sahte istemciyle (Ollama gerekmez) + bir @ollama testi."""

from typing import Any

import pytest

from app.core.config import Settings
from app.core.errors import ModelMissingError, OllamaUnavailableError, ProviderError
from app.rag.embedding import OllamaEmbedder, build_embedder


class FakeClient:
    """ollama.Client.embed taklidi: her metin için [uzunluk, sıra] vektörü döner."""

    def __init__(self, error: Exception | None = None) -> None:
        self.calls: list[dict[str, Any]] = []
        self.error = error

    def embed(
        self, model: str, input: list[str], options: Any = None, keep_alive: Any = None
    ) -> dict[str, Any]:
        self.calls.append(
            {"model": model, "input": list(input), "options": options, "keep_alive": keep_alive}
        )
        if self.error is not None:
            raise self.error
        return {"embeddings": [[float(len(t)), float(i)] for i, t in enumerate(input)]}


class StatusError(Exception):
    def __init__(self, message: str, status_code: int) -> None:
        super().__init__(message)
        self.status_code = status_code


def make(client: FakeClient, **kwargs: Any) -> OllamaEmbedder:
    return OllamaEmbedder("embeddinggemma", "http://x", client=client, **kwargs)


def test_paketleme_sirayi_korur() -> None:
    client = FakeClient()
    texts = [f"metin {i:02d}" + "x" * i for i in range(7)]
    vectors = make(client, batch_size=3).embed_documents(texts)
    assert [len(c["input"]) for c in client.calls] == [3, 3, 1]
    assert [v[0] for v in vectors] == [float(len(t)) for t in texts]


def test_bos_liste_istek_gondermez() -> None:
    client = FakeClient()
    assert make(client).embed_documents([]) == []
    assert client.calls == []


def test_onekler_varsayilan_kapali() -> None:
    client = FakeClient()
    emb = make(client)
    emb.embed_documents(["a"])
    emb.embed_query("b")
    assert client.calls[0]["input"] == ["a"]
    assert client.calls[1]["input"] == ["b"]
    assert client.calls[0]["options"] is None


def test_onekler_ve_cpu_modu() -> None:
    client = FakeClient()
    emb = make(client, query_prefix="Q: ", document_prefix="D: ", num_gpu=0)
    emb.embed_documents(["a"])
    emb.embed_query("b")
    assert client.calls[0]["input"] == ["D: a"]
    assert client.calls[1]["input"] == ["Q: b"]
    assert client.calls[0]["options"] == {"num_gpu": 0}


def test_ad_ayarlari_yansitir() -> None:
    assert make(FakeClient()).name != make(FakeClient(), query_prefix="Q: ").name


def test_baglanti_hatasi() -> None:
    with pytest.raises(OllamaUnavailableError):
        make(FakeClient(ConnectionError("refused"))).embed_query("a")


def test_model_eksik() -> None:
    err = StatusError("model 'embeddinggemma' not found", 404)
    with pytest.raises(ModelMissingError) as info:
        make(FakeClient(err)).embed_documents(["a"])
    assert "ollama pull embeddinggemma" in info.value.user_message


def test_eksik_vektor_saglayici_hatasi() -> None:
    class Short(FakeClient):
        def embed(self, model: str, input: list[str], options: Any = None) -> dict[str, Any]:
            return {"embeddings": []}

    with pytest.raises(ProviderError):
        make(Short()).embed_query("a")


def test_ayarlardan_kurulum(settings: Settings) -> None:
    emb = build_embedder(settings)
    assert emb.model == "embeddinggemma"
    assert emb.batch_size == 32
    assert emb.num_gpu == 0  # CPU: GPU sohbet modeline kalır (F14.1)


@pytest.mark.ollama
def test_gercek_ollama(settings: Settings) -> None:
    emb = build_embedder(settings)
    docs = emb.embed_documents(["İş sağlığı ve güvenliği", "Çalışanların yükümlülükleri"])
    query = emb.embed_query("İşverenin yükümlülükleri nelerdir?")
    assert len(docs) == 2
    assert len(docs[0]) == len(query) > 100
    assert docs[0] != docs[1]


def test_keep_alive_iletilir() -> None:
    """F11.2: embedding modeli Ollama'nın 5 dk'lık varsayılanıyla bellekten düşmesin."""
    client = FakeClient()
    make(client, keep_alive="30m").embed_query("soru")
    assert client.calls[0]["keep_alive"] == "30m"
    plain = FakeClient()
    make(plain).embed_query("soru")
    assert plain.calls[0]["keep_alive"] is None


def test_ayarlardan_keep_alive(settings: Settings) -> None:
    embedder = build_embedder(settings)
    assert isinstance(embedder, OllamaEmbedder)
    assert embedder.keep_alive == "30m"
