"""Arama ölçütleri (saf fonksiyonlar; v1 `olcum.py` ile aynı tanımlar).

- Kanıt sırası: kanıt cümlesini içeren, DOĞRU dokümandan gelen ilk parçanın sırası (1'den).
  Karşılaştırmadan önce iki taraftaki boşluk ve satır sonları tek boşluğa indirilir.
- Bir soru ilk k parçada "bulundu" sayılır ⇔ BÜTÜN kanıtlarının sırası ≤ k.
- Recall@k: bulunan soruların oranı. "yok" kategorisi (kanıtı yok) sayılmaz.
- MRR (v2 eki): soru sırası = kanıt sıralarının en büyüğü (hepsinin geldiği an);
  1/sıra'ların ortalaması, getirilen parçalarda yoksa 0.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass

K_VALUES = (1, 2, 4, 6, 8)
CATEGORIES = ("basit", "sayi", "coklu", "devam")
NO_ANSWER_CATEGORY = "yok"


def normalize_spaces(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


@dataclass(frozen=True)
class RetrievedText:
    filename: str
    text: str


def evidence_ranks(
    evidences: Sequence[str], expected_filename: str, retrieved: Sequence[RetrievedText]
) -> list[int | None]:
    """Her kanıt için onu içeren ilk parçanın sırası; hiçbirinde yoksa None."""
    normalized = [(r.filename, normalize_spaces(r.text)) for r in retrieved]
    ranks: list[int | None] = []
    for evidence in evidences:
        needle = normalize_spaces(evidence)
        found = None
        for position, (filename, text) in enumerate(normalized, start=1):
            if filename == expected_filename and needle in text:
                found = position
                break
        ranks.append(found)
    return ranks


def question_rank(ranks: Sequence[int | None]) -> int | None:
    """Bütün kanıtların geldiği sıra (en büyük sıra); biri bile yoksa None."""
    if not ranks or any(r is None for r in ranks):
        return None
    return max(r for r in ranks if r is not None)


def found_within(ranks: Sequence[int | None], k: int) -> bool:
    rank = question_rank(ranks)
    return rank is not None and rank <= k


def recall_at(all_ranks: Sequence[Sequence[int | None]], k: int) -> float | None:
    if not all_ranks:
        return None
    return sum(found_within(r, k) for r in all_ranks) / len(all_ranks)


def mean_reciprocal_rank(all_ranks: Sequence[Sequence[int | None]]) -> float | None:
    if not all_ranks:
        return None
    total = 0.0
    for ranks in all_ranks:
        rank = question_rank(ranks)
        total += 1.0 / rank if rank is not None else 0.0
    return total / len(all_ranks)
