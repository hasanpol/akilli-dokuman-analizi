"""Modelin alıntılarını kaynakla karşılaştırma (F14.5).

HÜKÜM bölümünde model `[4] "…"` diye alıntı yapar. Ölçümde iki hata görüldü:
  1. Alıntı doğru, numara yanlış (cevapların yaklaşık dörtte biri): kullanıcı [4]'e tıklayınca
     başka bir madde açılır. Alıntının gerçekten geçtiği kaynak kodla bulunur, numara değişir.
  2. Alıntı hiçbir kaynakta yok (seyrek): model tablodaki Haziran satırını "Temmuz" diye yazar.
     Alıntıda hiçbir kaynakta geçmeyen bir kelime ya da sayı varsa uydurma sayılır.
     `ChatService` cevabı göstermeden, uyarıyla bir kez daha yazdırır.
Karşılaştırma art arda gelen ikişer kelimeyle yapılır; noktalama ve büyük harf farkı sayılmaz.
"""

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field

from app.rag.text import turkish_lower

_QUOTE = re.compile(r'^\[(\d+)\] "(.*?)"?\s*$', re.MULTILINE)
_ELLIPSIS = re.compile(r"\.\.\.|…")
_WORD = re.compile(r"\w+")
_CITATION = re.compile(r"\[\d+(?:\s*[,;]\s*\d+)*\]")
_OPEN_CITATION = re.compile(r"\[[\d,;\s]*$")

# Alıntının kelime çiftlerinden bu kadarı kaynakta varsa "orada geçiyor" / "geçmiyor".
# Ölçümde (311 alıntı) değerler iki uçta toplandı: doğru kaynakta ≥ 0,75, yanlışta ≤ 0,56.
FOUND, NOT_FOUND = 0.7, 0.6
INVENTED = 0.5


def _pairs(text: str) -> list[tuple[str, str]]:
    words = _WORD.findall(turkish_lower(text))
    return list(zip(words, words[1:], strict=False))


def _stem(word: str) -> str:
    """Ek farkı uydurma sayılmasın: "veritabanında" ile "veritabanları" aynı başlar."""
    return word if word.isdigit() else word[:5]


@dataclass(frozen=True)
class QuoteCheck:
    rule: str  # numaraları düzeltilmiş HÜKÜM metni
    renumber: dict[int, tuple[int, ...]] = field(default_factory=dict)
    invented: list[str] = field(default_factory=list)  # hiçbir kaynakta olmayan alıntılar
    unknown: list[str] = field(default_factory=list)  # onlarda geçen, kaynaklarda olmayan kelimeler
    all_invented: bool = False  # dayanak gösterilen tek bir gerçek alıntı bile yok


def check_quotes(rule: str, sources: Mapping[int, str]) -> QuoteCheck:
    """`sources`: modele verilen parçalar {numara: metin}."""
    pairs = {n: set(_pairs(text)) for n, text in sources.items()}
    known = {_stem(w) for text in sources.values() for w in _WORD.findall(turkish_lower(text))}
    moved: dict[int, set[int]] = {}
    kept: set[int] = set()
    invented: list[str] = []
    strange: list[str] = []

    def place(match: re.Match[str]) -> str:
        label, quote = int(match.group(1)), match.group(2)
        wanted = [p for part in _ELLIPSIS.split(quote) for p in _pairs(part)]
        if not wanted or not pairs:
            kept.add(label)
            return match.group()
        share = {n: sum(p in found for p in wanted) / len(wanted) for n, found in pairs.items()}
        best = max(share, key=lambda n: share[n])
        # Son kelime yarım kalmış olabilir (alıntı uzunluk sınırında kesilir).
        words = _WORD.findall(turkish_lower(quote))[:-1]
        unknown = [w for w in words if len(w) > 2 and _stem(w) not in known]
        if share[best] < INVENTED or unknown:
            invented.append(quote)
            strange.extend(unknown)
            return match.group()
        if share.get(label, 0.0) < NOT_FOUND and share[best] >= FOUND:
            moved.setdefault(label, set()).add(best)
            return match.group().replace(f"[{label}]", f"[{best}]", 1)
        kept.add(label)
        return match.group()

    corrected = _QUOTE.sub(place, rule)
    # Aynı numaranın doğru bir alıntısı da varsa cevaptaki numara iki kaynağı da gösterir.
    renumber = {
        label: tuple(sorted(targets | ({label} if label in kept else set())))
        for label, targets in moved.items()
    }
    return QuoteCheck(
        corrected,
        renumber,
        list(dict.fromkeys(invented)),
        list(dict.fromkeys(strange)),
        all_invented=bool(invented) and not kept and not moved,
    )


class CitationRewriter:
    """Akan cevaptaki kaynak numaralarını değiştirir. Parça "[1" ile biterse gerisi beklenir."""

    def __init__(self, renumber: Mapping[int, Iterable[int]]) -> None:
        self._renumber = {n: tuple(targets) for n, targets in renumber.items()}
        self._held = ""

    def feed(self, text: str) -> str:
        if not self._renumber:
            return text
        text, self._held = self._held + text, ""
        if tail := _OPEN_CITATION.search(text):
            text, self._held = text[: tail.start()], tail.group()
        return _CITATION.sub(self._replace, text)

    def finish(self) -> str:
        rest, self._held = self._held, ""
        return rest

    def _replace(self, match: re.Match[str]) -> str:
        targets = [
            target
            for number in map(int, re.findall(r"\d+", match.group()))
            for target in self._renumber.get(number, (number,))
        ]
        return "".join(f"[{n}]" for n in dict.fromkeys(targets))
