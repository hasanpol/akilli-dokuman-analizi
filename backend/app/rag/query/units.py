"""Yalnız bir birimi ilgilendiren belgeler (F14.2).

Üniversite mevzuatında genel yönetmeliğin yanında tek bir fakültenin ya da tek bir öğrenci
grubunun yönergeleri de bulunur. "Bütünlemeye girebilir miyim?" sorusunda Diş Hekimliği
Fakültesi yönergesi kelime olarak çok benzer ama cevap orada değildir. Burada iki iş var:
  - `is_mismatch`: belge özel bir birime ait, soru o birimden söz etmiyor (sırası düşürülür),
  - `is_unit_specific`: belge adı özel bir birimi gösteriyor (istemde uyarı notu yazılır).
Belge atılmaz, yalnız geriye düşer; kullanıcı kapsamda sadece o belgeyi seçtiyse yine bulunur.
"""

import re

from app.rag.text import turkish_lower

# (belge adında aranan, soruda geçerse "o birimi soruyor" sayılan)
_SPECIAL: tuple[tuple[re.Pattern[str], re.Pattern[str]], ...] = tuple(
    (re.compile(document), re.compile(question))
    for document, question in (
        (r"diş hekimliği", r"diş|hekim"),
        (r"\btıp\b", r"\btıp|hekim|diş|hastane"),
        (r"ilahiyat", r"ilahiyat|arapça"),
        (r"konservatuvar", r"konservatuvar|yarı zamanlı eğitim|müzik|bale|sahne"),
        (r"veteriner", r"veteriner"),
        (r"eczacılık", r"ecza"),
        (r"hukuk fakültesi", r"hukuk"),
        (r"yabancı dil", r"hazırlık|yabancı dil|ingilizce|almanca|fransızca|yadyo|muafiyet sınav"),
        (r"uluslararası öğrenci", r"uluslararası|yabancı uyruk|yurt dışı|yabancı öğrenci"),
        (r"engelli", r"engel"),
        (r"özel öğrenci", r"özel öğrenci"),
        (r"değişim program", r"değişim|erasmus|farabi|mevlana|yurt dışı"),
    )
)
_UNIT_NAME = re.compile(
    r"fakültesi\b|yüksekokulu\b|yüksekokulları\b|konservatuvarı\b|diş hekimliği|yabancı dil"
)


def is_mismatch(filename: str, question: str) -> bool:
    """Belge özel bir birime/gruba ait ve soru ondan hiç söz etmiyor mu?"""
    name, text = turkish_lower(filename), turkish_lower(question)
    return any(doc.search(name) and not ask.search(text) for doc, ask in _SPECIAL)


def is_unit_specific(filename: str) -> bool:
    return _UNIT_NAME.search(turkish_lower(filename)) is not None
