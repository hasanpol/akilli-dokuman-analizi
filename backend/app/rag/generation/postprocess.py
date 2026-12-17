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
F14.3'te cevap metni de toparlanır (`tidy`): "[7, 10]" → "[7][10]" (arayüz her numarayı ayrı
bağlantı yapar) ve bilgi verilmiş bir cevabın başına ya da sonuna takılan "Bu bilgi dokümanda yok."
kuyruğu silinir; kullanıcı hem cevap hem "yok" görmez.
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


_PAREN_CITATION = re.compile(r"\((\[\d+\](?:\s*,?\s*\[\d+\])*)\)")
_RANGE_CITATION = re.compile(r"\[(\d+)\]\s*[-–]\s*\[(\d+)\]")  # "[7]-[10]"
_GROUP_CITATION = re.compile(r"\[(\d+(?:\s*[-–,.]\s*\d+)+)\]")  # "[7, 10]", "[2-3]"
_CLAUSE_CITATION = re.compile(r"\[(\d+)\s*\([^\[\]()]{1,4}\)\]")  # "[4(3)]": fıkra numarasıyla
_LOOP = re.compile(r"(.{2,200}?)\1{4,}\Z", re.DOTALL)  # aynı söz en az 5 kez
_TAIL = re.compile(
    rf"(?:\n|(?<=[.!?\]])\s)\s*\*{{0,2}}{re.escape(NOT_FOUND_SENTENCE)}\*{{0,2}}\s*$"
)
_MIN_CONTENT = 20  # kuyruk silinince geride en az bu kadar harf kalmalı


def without_loop(text: str) -> str:
    """Sondaki döngüyü (aynı sözün art arda çok kez yazılması) tek yinelemeye indirir. Küçük
    modeller bazen "---" ya da aynı cümleyi sınır dolana kadar yazar; `ChatService` metin
    kısalırsa üretimi durdurur."""
    match = _LOOP.search(text)
    if match is None or not match.group().strip():
        return text
    unit = match.group(1)
    kept = unit if any(c.isalnum() for c in unit) else ""
    return (text[: match.start()] + kept).rstrip()


def tidy(answer: str) -> str:
    """Atıf yazımını tek biçime getirir ve cevapla çelişen "yok" cümlesini siler."""
    text = _CLAUSE_CITATION.sub(r"[\1]", answer.strip())
    text = _RANGE_CITATION.sub(r"[\1][\2]", text)
    text = _PAREN_CITATION.sub(lambda m: re.sub(r"[,\s]+", "", m.group(1)), text)
    text = _GROUP_CITATION.sub(
        lambda m: "".join(f"[{n}]" for n in re.findall(r"\d+", m.group(1))), text
    )
    without_tail = _TAIL.sub("", text).rstrip()
    if len(without_tail) >= _MIN_CONTENT:
        text = without_tail
    if text.startswith(NOT_FOUND_SENTENCE):
        rest = text[len(NOT_FOUND_SENTENCE) :].strip()
        # "Yok. Ancak …": bilgi ikinci cümlede, o kalır. Başka bir devam, kaynaksız tahmindir.
        hedged = _HEDGE.match(normalize(rest)) is not None
        text = rest if hedged and len(rest) >= _MIN_CONTENT else NOT_FOUND_SENTENCE
    return text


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
    text = tidy(answer)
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
