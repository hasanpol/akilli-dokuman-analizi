"""Vektör deposu: Chroma adaptörü (F1.4).

v1'den farkları:
  - LangChain sarmalayıcısı yok; chromadb doğrudan kullanılıyor (PLAN K-03).
  - Embedding'i Chroma değil biz hesaplıyoruz ve vektörü hazır veriyoruz; böylece hangi
    modelin, hangi önekle kullanıldığı tek yerde (embedder) denetlenir.
  - Mesafe türü açıkça veriliyor (v1 ile aynı: l2) ve anonim telemetri kapalı (PLAN D2).
Parça kimliği v1 ile aynı biçimde: "<parmak_izi>_<parça_no>".
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.rag.types import Chunk, StoredChunk

COLLECTION_NAME = "library"


@dataclass(frozen=True)
class VectorHit:
    """Chroma'nın ham sonucu: mesafe küçükse daha yakın (benzerliğe çeviri rag/retrieval'da)."""

    chunk: StoredChunk
    distance: float


def _to_stored(chunk_id: str, text: str, meta: Mapping[str, Any]) -> StoredChunk:
    return StoredChunk(
        chunk_id=chunk_id,
        document_id=str(meta["document_id"]),
        filename=str(meta["filename"]),
        page=int(meta["page"]),
        chunk_index=int(meta["chunk_index"]),
        text=text,
        heading=str(meta.get("heading", "")),  # F13.6 öncesi parçalarda yok
    )


def _as_vectors(embeddings: Sequence[Sequence[float]]) -> list[Sequence[float]]:
    return [list(e) for e in embeddings]


class VectorStore:
    def __init__(self, persist_dir: Path, distance: str = "l2") -> None:
        persist_dir.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(
            path=str(persist_dir), settings=ChromaSettings(anonymized_telemetry=False)
        )
        # chromadb bu sözlüğü TypedDict olarak bekliyor; mesafe çalışma anında doğrulanır.
        configuration: Any = {"hnsw": {"space": distance}}
        self._collection = self._client.get_or_create_collection(
            COLLECTION_NAME, configuration=configuration, embedding_function=None
        )

    @property
    def distance(self) -> str:
        config: Any = self._collection.configuration
        return str(config["hnsw"]["space"])

    @property
    def max_batch_size(self) -> int:
        """Chroma'nın tek yazmada kabul ettiği en fazla kayıt."""
        return int(self._client.get_max_batch_size())

    def add(
        self,
        document_id: str,
        filename: str,
        chunks: Sequence[Chunk],
        embeddings: Sequence[Sequence[float]],
    ) -> None:
        if len(chunks) != len(embeddings):
            raise ValueError("Parça ve vektör sayıları eşit olmalı.")
        # F16.1: Chroma tek seferde sınırlı sayıda kayıt alır (5461); fazlası hata verir.
        # Büyük dokümanlar bu yüzden paket paket yazılır. Yarıda hata olursa yükleme servisi
        # dokümanın bütün parçalarını siler.
        size = self.max_batch_size
        for first in range(0, len(chunks), size):
            batch = chunks[first : first + size]
            self._collection.add(
                ids=[f"{document_id}_{c.index}" for c in batch],
                embeddings=_as_vectors(embeddings[first : first + size]),
                documents=[c.text for c in batch],
                metadatas=[
                    {
                        "document_id": document_id,
                        "filename": filename,
                        "page": c.page,
                        "chunk_index": c.index,
                        **({"heading": c.heading} if c.heading else {}),
                    }
                    for c in batch
                ],
            )

    def delete_document(self, document_id: str) -> None:
        self._collection.delete(where={"document_id": document_id})

    def count(self, document_id: str | None = None) -> int:
        if document_id is None:
            return self._collection.count()
        return len(self._collection.get(where={"document_id": document_id}, include=[])["ids"])

    def get_document_chunks(self, document_id: str) -> list[StoredChunk]:
        """Bir dokümanın parçaları, PDF'teki sırasıyla."""
        result = self._collection.get(
            where={"document_id": document_id}, include=["documents", "metadatas"]
        )
        documents = result["documents"] or []
        metadatas = result["metadatas"] or []
        chunks = [
            _to_stored(cid, text, meta)
            for cid, text, meta in zip(result["ids"], documents, metadatas, strict=True)
        ]
        return sorted(chunks, key=lambda c: c.chunk_index)

    def all_chunks(self) -> list[StoredChunk]:
        """Kütüphanedeki bütün parçalar (sözcük araması dizini için), doküman ve sıra düzeninde."""
        result = self._collection.get(include=["documents", "metadatas"])
        chunks = [
            _to_stored(cid, text, meta)
            for cid, text, meta in zip(
                result["ids"], result["documents"] or [], result["metadatas"] or [], strict=True
            )
        ]
        return sorted(chunks, key=lambda c: (c.document_id, c.chunk_index))

    def get_chunks(self, chunk_ids: Sequence[str]) -> dict[str, StoredChunk]:
        """Parça kimliği → parça (komşu parça genişletmesi için); olmayan kimlik atlanır."""
        if not chunk_ids:
            return {}
        result = self._collection.get(ids=list(chunk_ids), include=["documents", "metadatas"])
        return {
            cid: _to_stored(cid, text, meta)
            for cid, text, meta in zip(
                result["ids"], result["documents"] or [], result["metadatas"] or [], strict=True
            )
        }

    def get_embeddings(self, chunk_ids: Sequence[str]) -> dict[str, list[float]]:
        """Parça kimliği → saklanan vektör (MMR'nin parçalar arası benzerlik hesabı için)."""
        if not chunk_ids:
            return {}
        result = self._collection.get(ids=list(chunk_ids), include=["embeddings"])
        embeddings: Any = result["embeddings"]
        return {
            cid: [float(x) for x in e] for cid, e in zip(result["ids"], embeddings, strict=True)
        }

    def document_ids(self) -> list[str]:
        """Koleksiyonda parçası olan dokümanlar (sözcük araması dizini için)."""
        metadatas = self._collection.get(include=["metadatas"])["metadatas"] or []
        return sorted({str(m["document_id"]) for m in metadatas})

    def query(
        self, embedding: Sequence[float], k: int, document_ids: Sequence[str] | None = None
    ) -> list[VectorHit]:
        """Vektöre en yakın k parça. document_ids verilirse yalnızca o dokümanlarda arar;
        boş liste verilirse hiçbir dokümanda aramaz (kapsam boş)."""
        if document_ids is not None and len(document_ids) == 0:
            return []
        where: Any = {"document_id": {"$in": list(document_ids)}} if document_ids else None
        result = self._collection.query(
            query_embeddings=_as_vectors([embedding]),
            n_results=k,
            where=where,
            include=["documents", "metadatas", "distances"],
        )
        ids = result["ids"][0]
        documents = (result["documents"] or [[]])[0]
        metadatas = (result["metadatas"] or [[]])[0]
        distances = (result["distances"] or [[]])[0]
        return [
            VectorHit(chunk=_to_stored(cid, text, meta), distance=float(dist))
            for cid, text, meta, dist in zip(ids, documents, metadatas, distances, strict=True)
        ]
