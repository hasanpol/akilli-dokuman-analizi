"""Yeniden sıralayıcı istemcisi (F14.2): çapraz kodlayıcı, llama-server `/v1/rerank`.

Embedding soruyu ve parçayı AYRI AYRI vektöre çevirir, sonra karşılaştırır; ayrıntı kaybolur.
Çapraz kodlayıcı (bge-reranker-v2-m3) soruyu ve parçayı BİRLİKTE okuyup tek bir puan verir.
Bütün kütüphanede çalıştırmak için yavaştır, bu yüzden yalnız ilk aramanın bulduğu 50 adayı
yeniden sıralar (RTX 4050'de ~0,5 sn).

Sunucu yoksa ya da hata verirse `scores` None döner: arama sıralayıcısız devam eder, kullanıcı
hata görmez.
"""

import logging
from collections.abc import Callable, Sequence
from typing import Protocol

import httpx

logger = logging.getLogger(__name__)

# Sunucuda bir çift (soru + parça) en çok 1024 token; taşan istek bütünüyle reddedilir.
MAX_QUERY_CHARS = 700
MAX_DOCUMENT_CHARS = 1500


class Reranker(Protocol):
    def scores(self, query: str, documents: Sequence[str]) -> list[float] | None:
        """Her belge için puan (büyük = daha ilgili); sıralayıcı yoksa None."""
        ...


class LlamaReranker:
    def __init__(
        self,
        base_url: Callable[[], str | None],
        client: httpx.Client | None = None,
        timeout: float = 20.0,
    ) -> None:
        """`base_url`: sıralayıcı sunucusunun adresi; şu an çalışmıyorsa None döner."""
        self._base_url = base_url
        self._client = client if client is not None else httpx.Client(timeout=timeout)

    def scores(self, query: str, documents: Sequence[str]) -> list[float] | None:
        url = self._base_url()
        if url is None or not documents:
            return None
        payload = {
            "query": query[-MAX_QUERY_CHARS:],
            "documents": [d[:MAX_DOCUMENT_CHARS] for d in documents],
        }
        try:
            response = self._client.post(f"{url}/v1/rerank", json=payload)
            response.raise_for_status()
            result = [float("-inf")] * len(documents)
            for item in response.json()["results"]:
                result[int(item["index"])] = float(item["relevance_score"])
            return result
        except (httpx.HTTPError, KeyError, ValueError, IndexError) as exc:
            logger.warning("Yeniden sıralama yapılamadı, sıralayıcısız devam: %s", exc)
            return None
