"""Yürürlükten kaldırılmış belgeleri aramadan çıkarma (F13.6).

Kütüphanede bir mevzuatın hem eski hem yeni sürümü bulunabiliyor (ör. 2017 ve 2023 atama
ölçütleri). İkisi birbirine çok benzediği için arama eski hükmü de getirir ve model onu cevap
diye verir. Yeni belge, hangi belgeyi kaldırdığını kendi metninde yazar:
    "… Öğretim Üyeliğine Yükseltilme ve Atanma Ölçütleri yürürlükten kaldırılmıştır."
Bu sarmalayıcı o cümleyi bulur; cümlede adı geçen belge kütüphanedeyse aramaya katmaz.

  - Yalnız kaldıran belge de kapsamdaysa uygulanır. Kullanıcı sadece eski belgeyi seçerse
    eski belgede aranır.
  - Belge adı = dosya adı. Adın anlamlı kelimeleri cümlede aynı sırayla, birbirine yakın ve adın
    başından itibaren geçmelidir: "Uygulamalı Eğitimler Yönergesi", "… Eğitim-Öğretim ve Sınav
    Uygulamaları Yönergesi" cümlesiyle eşleşmez.
  - İki belge birbirini kaldırıyor görünüyorsa (aynı adlı sürümler) hangisinin yeni olduğu
    bilinemez; ikisi de aramada kalır.
"""

import re
from collections.abc import Mapping, Sequence
from pathlib import PurePath

from app.rag.retrieval.base import ChunkSource, Retriever
from app.rag.retrieval.lexical import turkish_lower
from app.rag.types import ScoredChunk

_REPEAL = re.compile(r"yürürlükten\s+kaldırılmıştır")
_SENTENCE_START = re.compile(r"(?<=[a-zçğıöşü)])\.\s")
_WORD = re.compile(r"[^\W\d_]+")
_CLAUSE_LENGTH = 600
_MIN_WORDS = 3  # "Yönerge.pdf" gibi genel adlar eşleşmesin
_STEM = 4  # "Alanı" ↔ "Alanlarında"
# Cümlede belge adından hemen önce gelebilen kelimelerin kökleri: "Çukurova Üniversitesi …",
# "kabul edilen …", "yayımlanan …", "sayılı …".
_BEFORE_NAME = frozenset({"üniv", "edil", "yayı", "sayı", "adlı"})


def _stems(text: str) -> list[str]:
    return [w[:_STEM] for w in _WORD.findall(turkish_lower(text)) if len(w) >= _STEM]


def _names_document(clause: Sequence[str], name: Sequence[str]) -> bool:
    """`name` kelimeleri `clause` içinde bir belge adı olarak geçiyor mu?"""
    if len(set(name)) < _MIN_WORDS:
        return False
    for start, word in enumerate(clause):
        if word != name[0] or (start > 0 and clause[start - 1] not in _BEFORE_NAME):
            continue
        window = iter(clause[start : start + 2 * len(name)])
        if all(part in window for part in name):  # sıralı geçiş
            return True
    return False


def repeal_clauses(text: str) -> list[str]:
    """Metindeki her "… yürürlükten kaldırılmıştır" cümlesi."""
    flat = " ".join(text.split())
    clauses = []
    for match in _REPEAL.finditer(flat):
        before = flat[max(0, match.start() - _CLAUSE_LENGTH) : match.start()]
        clauses.append(_SENTENCE_START.split(before)[-1])
    return clauses


def find_superseded(texts: Mapping[str, str], filenames: Mapping[str, str]) -> dict[str, set[str]]:
    """Kaldırılmış belge → onu kaldıran belgeler (hepsi belge kimliği)."""
    names = {i: _stems(PurePath(name).stem) for i, name in filenames.items()}
    result: dict[str, set[str]] = {}
    for repealing, text in texts.items():
        for clause in map(_stems, repeal_clauses(text)):
            for document, words in names.items():
                if document != repealing and _names_document(clause, words):
                    result.setdefault(document, set()).add(repealing)
    return {
        old: kept
        for old, new in result.items()
        if (kept := {n for n in new if old not in result.get(n, set())})
    }


class SupersededFilter:
    """Asıl aramayı, kaldırılmış belgeleri kapsamdan çıkararak çağırır."""

    def __init__(self, inner: Retriever, source: ChunkSource) -> None:
        self.inner = inner
        self._source = source
        self._count = -1
        self._superseded: dict[str, set[str]] = {}
        self._documents: list[str] = []

    @property
    def name(self) -> str:
        return f"{self.inner.name}+yururluk"

    def superseded(self) -> dict[str, set[str]]:
        """Kütüphane değiştikçe yenilenir (parça sayısından anlaşılır, BM25 dizini gibi)."""
        count = self._source.count()
        if count != self._count:
            texts: dict[str, list[str]] = {}
            filenames: dict[str, str] = {}
            for chunk in self._source.all_chunks():
                texts.setdefault(chunk.document_id, []).append(chunk.text)
                filenames[chunk.document_id] = chunk.filename
            joined = {i: "\n".join(parts) for i, parts in texts.items()}
            self._superseded = find_superseded(joined, filenames)
            self._documents = list(filenames)
            self._count = count
        return self._superseded

    def retrieve(
        self, query: str, k: int, document_ids: Sequence[str] | None = None
    ) -> list[ScoredChunk]:
        superseded = self.superseded()
        if superseded and document_ids != []:
            scope = set(self._documents if document_ids is None else document_ids)
            dropped = {old for old, new in superseded.items() if old in scope and new & scope}
            if dropped:
                base = self._documents if document_ids is None else document_ids
                document_ids = [i for i in base if i not in dropped]
        return self.inner.retrieve(query, k, document_ids)
