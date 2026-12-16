"""Sözcük araması: BM25 (F2.5 deneyi).

Anlamsal (dense) arama "ev hizmetlerine uygulanır mı?" sorusunda tek satırlık
"c) Ev hizmetleri." maddesini kaçırıyordu (F2.4, soru 2). BM25 ise kelimenin kendisini arar:
sorudaki nadir kelimeler (ör. "ev") geçen parçalar öne çıkar.

BM25 skoru, sorgudaki her kelime için: idf · tf·(k1+1) / (tf + k1·(1 − b + b·|d|/ort|d|)).
Ek paket kullanılmadı: formül kısa ve böylece Türkçeye özgü küçük harfe çevirme ve kök
kırpma (`stem`) burada denetlenebiliyor.
"""

import math
import re
from collections import Counter
from collections.abc import Sequence

from app.rag.retrieval.base import ChunkSource
from app.rag.types import ScoredChunk, StoredChunk

_WORD = re.compile(r"\w+")


def turkish_lower(text: str) -> str:
    """Python'un lower()'ı "I" → "i" ve "İ" → "i̇" yapar; Türkçede I → ı, İ → i olmalı."""
    return text.replace("I", "ı").replace("İ", "i").lower()


def tokenize(text: str, stem: int = 0) -> list[str]:
    """Kelimelere böler; stem > 0 ise her kelimeyi ilk `stem` harfine kırpar.

    Türkçe eklemeli bir dil: "işverenin", "işverene", "işveren" aynı kökten. Basit ama
    bilinen bir yöntem, kelimenin ilk 5 harfini kök saymaktır (F2.5'te ölçüldü).
    """
    words = _WORD.findall(turkish_lower(text))
    return [w[:stem] for w in words] if stem > 0 else words


class BM25Index:
    def __init__(
        self, chunks: Sequence[StoredChunk], stem: int = 0, k1: float = 1.5, b: float = 0.75
    ) -> None:
        self.chunks = list(chunks)
        self.stem = stem
        self.k1 = k1
        self.b = b
        # Madde başlığı bilinen parçada (F13.6) belge ve madde adındaki kelimeler de aranır.
        self._tfs = [
            Counter(tokenize(f"{c.title}\n{c.text}" if c.heading else c.text, stem))
            for c in self.chunks
        ]
        self._lengths = [sum(tf.values()) for tf in self._tfs]
        self._avg_length = (sum(self._lengths) / len(self._lengths)) if self._lengths else 0.0
        doc_freq: Counter[str] = Counter()
        for tf in self._tfs:
            doc_freq.update(tf.keys())
        n = len(self.chunks)
        # BM25+ benzeri pozitif idf (çok yaygın kelime eksi skor üretmesin).
        self._idf = {t: math.log(1 + (n - df + 0.5) / (df + 0.5)) for t, df in doc_freq.items()}

    def scores(self, query: str) -> list[float]:
        terms = tokenize(query, self.stem)
        result = []
        for tf, length in zip(self._tfs, self._lengths, strict=True):
            score = 0.0
            norm = self.k1 * (1 - self.b + self.b * length / self._avg_length)
            for term in terms:
                freq = tf.get(term, 0)
                if freq:
                    score += self._idf[term] * freq * (self.k1 + 1) / (freq + norm)
            result.append(score)
        return result


class BM25Retriever:
    """Bütün kütüphane üzerinde BM25. Dizin, kütüphanedeki parça sayısı değişince yenilenir."""

    def __init__(self, source: ChunkSource, stem: int = 0) -> None:
        self._source = source
        self._stem = stem
        self._index: BM25Index | None = None
        self._indexed_count = -1

    @property
    def name(self) -> str:
        return f"bm25-stem{self._stem}" if self._stem else "bm25"

    def _current_index(self) -> BM25Index:
        count = self._source.count()
        if self._index is None or count != self._indexed_count:
            self._index = BM25Index(self._source.all_chunks(), self._stem)
            self._indexed_count = count
        return self._index

    def retrieve(
        self, query: str, k: int, document_ids: Sequence[str] | None = None
    ) -> list[ScoredChunk]:
        if k < 1 or (document_ids is not None and len(document_ids) == 0):
            return []
        index = self._current_index()
        allowed = set(document_ids) if document_ids is not None else None
        ranked = sorted(
            (
                ScoredChunk(chunk, score)
                for chunk, score in zip(index.chunks, index.scores(query), strict=True)
                if score > 0 and (allowed is None or chunk.document_id in allowed)
            ),
            key=lambda hit: hit.score,
            reverse=True,
        )
        return ranked[:k]
