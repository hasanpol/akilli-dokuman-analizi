"""Bölümlü cevabın akışını ayırma (F14.3).

`rag_chat@v4` modele üç bölüm yazdırır: HÜKÜM (kaynaktan alıntı), DEĞERLENDİRME (şartların
kullanıcının durumuyla karşılaştırılması) ve CEVAP. Küçük model sonucu ilk cümlede söyleyince
çoğu kez yanlış tarafa bağlanıyor, sonra onu savunuyordu; önce hükmü yazıp hesabı yapınca doğru
sonuca varıyor (F14 ölçümleri). Kullanıcı yalnız CEVAP'ı görür; ilk iki bölüm "Dayanak" olarak
cevabın altında açılır.

`SectionSplitter` token'ları alır; bölüm değişince `Section`, cevap metni geldikçe `Text` verir.
Model biçime uymazsa (Ollama'da biçim zorlanamaz) yazdığının tamamı cevap sayılır.
"""

import re
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Literal

SectionName = Literal["rule", "reasoning", "answer"]

# "CEVAP:", "**CEVAP:**", "## CEVAP" yazımlarının hepsi
_MARK = r"(?:^|\n)[#*\s]*{word}\b\s*(?::\s*\**|\**\s*:|\**\s*\n)\s*"
_REASONING = re.compile(_MARK.format(word="DEĞERLENDİRME"))
_ANSWER = re.compile(_MARK.format(word="CEVAP"))
_RULE = re.compile(_MARK.format(word="HÜKÜM"))


@dataclass(frozen=True)
class Section:
    name: SectionName


@dataclass(frozen=True)
class Text:
    text: str


class SectionSplitter:
    def __init__(self) -> None:
        self._buffer = ""
        self._section: SectionName = "rule"
        self._started = False  # cevabın ilk harfi verildi mi (baştaki boşluk atılır)
        self.answer = ""

    def feed(self, token: str) -> Iterator[Section | Text]:
        if self._section == "answer":
            yield from self._emit(token)
            return
        self._buffer += token
        if self._section == "rule" and _REASONING.search(self._buffer):
            self._section = "reasoning"
            yield Section("reasoning")
        # ":" ile biten işaretin ardından bir harf beklenir; yoksa "CEVAP" + ":" ayrı token'larda
        # gelirse işaret yarım tanınırdı.
        match = _ANSWER.search(self._buffer)
        if match and match.end() < len(self._buffer):
            self._section = "answer"
            rest = self._buffer[match.end() :]
            self._buffer = self._buffer[: match.start()]
            yield Section("answer")
            yield from self._emit(rest)

    def _emit(self, text: str) -> Iterator[Text]:
        if not self._started:
            text = text.lstrip()
        if text:
            self._started = True
            self.answer += text
            yield Text(text)

    def finish(self) -> Iterator[Text]:
        """Akış bitti. CEVAP bölümü hiç gelmediyse yazılanın tamamı cevap olur."""
        if self._section != "answer" and self._buffer.strip():
            text, self._buffer = self._buffer.strip(), ""
            self._section = "answer"
            yield from self._emit(text)

    @property
    def basis(self) -> dict[str, str]:
        """{"rule": alıntılar, "reasoning": değerlendirme}; bölüm yoksa boş sözlük."""
        if self._section != "answer" or not self._buffer:
            return {}
        parts = _REASONING.split(self._buffer, maxsplit=1)
        rule = _RULE.sub("", parts[0], count=1).strip()
        return {"rule": rule, "reasoning": parts[1].strip() if len(parts) > 1 else ""}
