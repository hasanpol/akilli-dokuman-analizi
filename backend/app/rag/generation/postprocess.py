"""Cevap son işlemi (F3.5): "yok" tespiti, atıf ayrıştırma, cevap durumu.

v1 "yok"u `"dokümanda yok" in cevap` alt dizgisiyle buluyordu (PLAN B3). Burada:
  - Metin normalize edilir: Türkçe küçük harf, Markdown işaretleri (* _ `) atılır, boşluklar
    teke iner, "dokumanda" gibi şapkasız/noktasız yazımlar da tanınır.
  - Kalıplar v1'inkileri (dokümanda yok / dokümanda bilgi yok / dokümanda bu bilgi yok) kapsar;
    modellerin başka söyleyişleri eklenir: "kaynaklarda bulunmuyor", "parçalarda yer almıyor",
    BİLGE'nin "…cevaplanmamıştır" gibi.
  - Yalnızca cevabın İLK CÜMLESİNE bakılır. Uzun bir cevabın sonundaki "gerisi dokümanda yok"
    cevabı "bulunamadı" yapmamalı. (v1 bütün metne bakıyordu.)
  - Çekinceli cevaplar ("dokümanda açıkça geçmiyor, ancak …ücreti saklıdır") bilgi verdiği için
    "cevaplandı" sayılır: "yok" ifadesinden sonra ilk iki cümlede ancak/fakat/ama/yine de gelirse.
  - v1'in 1.134 cevabında v1 yöntemiyle 13 fark; hepsi elle incelendi (F3.5 GÜNLÜK kaydı).
Atıflar: [1], [1][3], [1, 3] ve [1-3] biçimleri. Numara kaynak sayısı dışındaysa geçersiz sayılır.
"""

import re
from dataclasses import dataclass, field
from typing import Literal

AnswerStatus = Literal["answered", "not_found", "stopped", "error"]

NOT_FOUND_SENTENCE = "Bu bilgi dokümanda yok."

_DOC = r"(?:dok[uü]man(?:da|larda)|kaynak(?:ta|larda)|par[cç]a(?:da|larda)|metin(?:de|lerde))"
_NEG = r"(?:iyor|uyor|ıyor|amakta|emekte|maz|mez|ad[ıi]|ed[ıi]|em[ıi]ş|am[ıi]ş)"
# Olumsuz ekler açıkça yazılır: "belirtilmiş" (olumlu) ≠ "belirtilmemiş" (olumsuz).
_ABSENT = rf"(?:yok|(?:bulunm|yer alm|ge[cç]m|bahsedilm|belirtilm|verilm|söz edilm|değinilm){_NEG})"
NOT_FOUND_PATTERNS = (
    # "dokümanda yok", "dokümanda bu bilgi yok", "kaynaklarda bu konuda bilgi bulunmuyor" …
    re.compile(rf"{_DOC}(?: \S+){{0,4}}? {_ABSENT}"),
    # "bu bilgi dokümanda yer almıyor" sırası zaten üstte; "…cevaplanmamıştır" (BİLGE)
    re.compile(r"cevaplanm[ae]m[ıi]ş"),
    re.compile(r"cevap(?:ı|ını)? (?:içermiyor|içermemektedir)"),
)
_HEDGE = re.compile(r"\b(?:ancak|fakat|ama|yine de|bununla birlikte)\b")
_SENTENCE_END = re.compile(r"(?<=[.!?])\s|\n")
_CITATION = re.compile(r"\[(\d+(?:\s*[,\-–]\s*\d+)*)\]")


def normalize(text: str) -> str:
    text = text.replace("I", "ı").replace("İ", "i").lower()
    text = re.sub(r"[*_`#>]", "", text)
    return re.sub(r"\s+", " ", text).strip()


def first_sentence(text: str) -> str:
    stripped = text.strip()
    return _SENTENCE_END.split(stripped, maxsplit=1)[0] if stripped else ""


def is_not_found(answer: str) -> bool:
    """Cevap "bu bilgi dokümanda yok" anlamına geliyor mu? (ilk cümleye bakılır)"""
    first = first_sentence(answer)
    sentence = normalize(first)
    match = next((m for p in NOT_FOUND_PATTERNS if (m := p.search(sentence))), None)
    if match is None:
        return False
    rest = answer.strip()[len(first) :]
    following = normalize(sentence[match.end() :] + " " + first_sentence(rest))
    return _HEDGE.search(following) is None


def parse_citations(answer: str) -> list[int]:
    """Cevaptaki kaynak numaraları, ilk geçiş sırasıyla ve tekrarsız."""
    numbers: list[int] = []
    for match in _CITATION.finditer(answer):
        for part in re.split(r"\s*,\s*", match.group(1)):
            bounds = re.split(r"\s*[\-–]\s*", part)
            low, high = int(bounds[0]), int(bounds[-1])
            span = range(low, high + 1) if high - low < 20 else (low, high)
            numbers.extend(n for n in span if n not in numbers)
    return numbers


@dataclass(frozen=True)
class PostProcessed:
    text: str
    status: AnswerStatus
    citations: list[int] = field(default_factory=list)  # geçerli atıflar (1..kaynak sayısı)
    invalid_citations: list[int] = field(default_factory=list)  # var olmayan kaynağa atıf


def postprocess(
    answer: str, source_count: int, *, stopped: bool = False, failed: bool = False
) -> PostProcessed:
    """Model çıktısını mesaj durumuna çevirir.

    Öncelik: hata > durduruldu > bulunamadı > cevaplandı. Boş cevap "bulunamadı" sayılır
    (kullanıcıya gösterilecek bir bilgi yok); değerlendirme bunu ayrıca işaretler.
    """
    text = answer.strip()
    cited = parse_citations(text)
    valid = [n for n in cited if 1 <= n <= source_count]
    invalid = [n for n in cited if not 1 <= n <= source_count]
    status: AnswerStatus
    if failed:
        status = "error"
    elif stopped:
        status = "stopped"
    elif not text or is_not_found(text):
        status = "not_found"
    else:
        status = "answered"
    return PostProcessed(text, status, valid, invalid)
