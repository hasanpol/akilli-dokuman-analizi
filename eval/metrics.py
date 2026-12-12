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


# ---------------------------------------------------------------- üretim ölçütleri (F3.7)
_WORD = re.compile(r"\w+")
_NUMBER = re.compile(r"\d+(?:[.,]\d+)*")


def _words(text: str) -> list[str]:
    lowered = text.replace("I", "ı").replace("İ", "i").lower()
    return _WORD.findall(lowered)


def token_f1(answer: str, expected: str) -> float:
    """Kelime örtüşmesi F1 (SQuAD tarzı): Türkçe küçük harf, noktalama yok sayılır."""
    answer_words, expected_words = _words(answer), _words(expected)
    if not answer_words or not expected_words:
        return 0.0
    remaining = list(expected_words)
    common = 0
    for word in answer_words:
        if word in remaining:
            remaining.remove(word)
            common += 1
    if common == 0:
        return 0.0
    precision = common / len(answer_words)
    recall = common / len(expected_words)
    return 2 * precision * recall / (precision + recall)


def numbers_in(text: str) -> set[str]:
    """Metindeki sayılar; "1.000" ve "1000" aynı sayılır."""
    return {n.replace(".", "").replace(",", ".") for n in _NUMBER.findall(text)}


def numbers_match(answer: str, expected: str) -> bool | None:
    """Beklenen cevaptaki bütün sayılar cevapta var mı? Beklenende sayı yoksa None."""
    wanted = numbers_in(expected)
    if not wanted:
        return None
    return wanted <= numbers_in(answer)


def cohen_kappa(
    first: Sequence[int],
    second: Sequence[int],
    labels: Sequence[int] = (0, 1, 2),
    weights: str | None = None,
) -> float:
    """İki puanlayıcının uyumu (şans düzeltmeli). weights="quadratic": 0↔2 ayrılığı 0↔1'den ağır.

    1 = tam uyum, 0 = şans düzeyi. Yorum (Landis-Koch): 0,61–0,80 önemli, > 0,80 neredeyse tam.
    """
    if len(first) != len(second) or not first:
        raise ValueError("İki puan listesi aynı uzunlukta ve boş olmamalı.")
    index = {label: i for i, label in enumerate(labels)}
    size, total = len(labels), len(first)
    observed = [[0.0] * size for _ in range(size)]
    for a, b in zip(first, second, strict=True):
        observed[index[a]][index[b]] += 1
    row = [sum(observed[i]) for i in range(size)]
    col = [sum(observed[i][j] for i in range(size)) for j in range(size)]

    def weight(i: int, j: int) -> float:
        if weights == "quadratic":
            return ((i - j) / (size - 1)) ** 2
        return 0.0 if i == j else 1.0

    disagree_observed = (
        sum(weight(i, j) * observed[i][j] for i in range(size) for j in range(size)) / total
    )
    disagree_expected = sum(
        weight(i, j) * row[i] * col[j] for i in range(size) for j in range(size)
    ) / (total * total)
    if disagree_expected == 0:
        return 1.0
    return 1 - disagree_observed / disagree_expected
