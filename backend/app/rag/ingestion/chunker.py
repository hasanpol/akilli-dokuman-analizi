"""Parçalama (F1.3, F2.5).

Chunker bir "strateji arayüzü"dür. `RecursiveChunker` ayırıcı ön ayarlarıyla çalışır:
  - recursive: v1'in parçalayıcısı (LangChain varsayılan ayırıcıları: "\n\n", "\n", " ", "").
  - sentence:  önce paragraf (araya boşluk girmiş boş satırlar dahil), sonra cümle sonu,
               sonra satır. PDF'teki boş satırlar çoğu zaman "\n \n" biçiminde geliyor ve
               v1 ayırıcısı bunları paragraf sınırı olarak görmüyordu.
  - structure: sentence + mevzuat yapısı: numaralı fıkra "(2) " ve bent "a) " başları.
Hangisinin varsayılan olacağına F2.5 ölçümü karar verir.

`ArticleChunker` (article, F13.6) mevzuatı madde madde böler ve her parçaya hangi maddeden
geldiğini yazar. Başlık aramaya da girer: "Dersin kredisi eşit olmalıdır" cümlesinin yaz
öğretimiyle ilgili olduğu ancak belge ve madde adından anlaşılır.
"""

import re
from typing import Protocol

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.rag.types import Chunk, Page


class Chunker(Protocol):
    """Her parçalayıcının uyduğu arayüz."""

    @property
    def uses_titles(self) -> bool:
        """Parça, belge ve madde adıyla birlikte mi vektöre çevrilir?"""
        ...

    @property
    def name(self) -> str:
        """Parçalayıcıyı ve ayarlarını anlatan kısa ad (index_version'a girer)."""
        ...

    def split(self, pages: list[Page]) -> list[Chunk]: ...


# Ön ayar → ayırıcılar (düzenli ifade, öncelik sırasıyla). None: LangChain varsayılanı (v1).
_PARAGRAPH = r"\n[ \t]*\n"
_SENTENCE_END = r"(?<=[.!?:])[ \t]*\n"
_SENTENCE = r"(?<=[.!?])[ \t]+"
CHUNKER_PRESETS: dict[str, list[str] | None] = {
    "recursive": None,
    "sentence": [_PARAGRAPH, _SENTENCE_END, _SENTENCE, r"\n", " ", ""],
    "structure": [
        _PARAGRAPH,
        r"\n(?=\(\d+\) )",  # fıkra: "(2) ..."
        r"\n(?=[a-zçğıöşü]\) )",  # bent: "a) ..."
        _SENTENCE_END,
        _SENTENCE,
        r"\n",
        " ",
        "",
    ],
}


class RecursiveChunker:
    """RecursiveCharacterTextSplitter, varsayılan 500 karakter, 50 örtüşme, v1 ayırıcıları.

    Her sayfa ayrı bölünür (bir parça iki sayfaya yayılmaz); v1'deki split_documents de
    sayfa sayfa çalışıyordu. Parça sırası (index) 1'den başlar ve doküman boyunca artar.
    """

    uses_titles = False  # yalnız parçanın metni vektöre çevrilir (v1)

    def __init__(self, size: int = 500, overlap: int = 50, preset: str = "recursive") -> None:
        if preset not in CHUNKER_PRESETS:
            raise ValueError(f"Bilinmeyen parçalayıcı: {preset!r}")
        self.size = size
        self.overlap = overlap
        self.preset = preset
        separators = CHUNKER_PRESETS[preset]
        if separators is None:
            self._splitter = RecursiveCharacterTextSplitter(chunk_size=size, chunk_overlap=overlap)
        else:
            self._splitter = RecursiveCharacterTextSplitter(
                chunk_size=size,
                chunk_overlap=overlap,
                separators=separators,
                is_separator_regex=True,
            )

    @property
    def name(self) -> str:
        # v1 ön ayarının adı F1'deki gibi kalır (index_version değişmesin).
        return f"{self.preset}-{self.size}-{self.overlap}"

    def split(self, pages: list[Page]) -> list[Chunk]:
        chunks: list[Chunk] = []
        for page in pages:
            for text in self._splitter.split_text(page.text):
                chunks.append(Chunk(index=len(chunks) + 1, page=page.number, text=text))
        return chunks


# "MADDE 6 -", "Madde 12: (1)", "GEÇİCİ MADDE 1 –". "madde 1.3.9'daki" gibi göndermeler değil.
_ARTICLE = re.compile(
    r"^\s*((?:(?:GEÇİCİ|Geçici|EK|Ek)\s+)?(?:MADDE|Madde)\s+\d+)\s*(?:[-–—:(]|\.(?!\d)|$)"
)
# "Tablo 2. Fen Bilimleri …", "TABLO 1: Düzey …"
_TABLE = re.compile(r"^\s*((?:Tablo|TABLO)\s+\d+)\s*[.:–-]\s*(.*)$")
# "2.1.1. İlk Atanma İçin Zorunlu Asgari Koşullar"
_NUMBERED = re.compile(r"^\s*(\d{1,2}(?:\.\d{1,2}){1,3})\.?\s+([A-ZÇĞİÖŞÜ].*)$")
# "BEŞİNCİ BÖLÜM" önceki maddeyi kapatır; "5. TEMEL ALANLAR VE ASGARİ ÖLÇÜTLER" başlık olur.
_PART = re.compile(r"^\s*[A-ZÇĞİÖŞÜ]+ BÖLÜM\s*$")
_CAPITALS = re.compile(r"^\s*(\d{1,2})\.\s+([A-ZÇĞİÖŞÜ][A-ZÇĞİÖŞÜ ,]{5,})$")
_LIST_ITEM = re.compile(r"^(?:\(|\d|[a-zçğıöşü]{1,2}\))")
_MAX_TITLE = 110
_MIN_SECTION = 80  # bundan kısa bölüm ("İKİNCİ BÖLÜM") tek başına parça olmaz
_ARTICLE_SEPARATORS = [
    _PARAGRAPH,
    r"\n(?=\s*\(\d+\))",  # fıkra: "(2) ..."
    r"\n(?=\s*[a-zçğıöşü]{1,2}\) )",  # bent: "a) ..."
    r"(?<=[.!?:;])[ \t]*\n",
    _SENTENCE,
    r"\n",
    " ",
    "",
]


def _is_title(line: str) -> bool:
    """Madde başlığı olabilecek kısa satır: "Ek sınavlar", "Danışman atanması"."""
    text = line.strip()
    return (
        3 < len(text) <= _MAX_TITLE
        and text[0].isupper()
        and text[-1] not in ".;:,"
        and _LIST_ITEM.match(text) is None
    )


def _join_short(sections: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """Çok kısa bölümü sonrakine, sayfanın sonundaysa öncekine ekler. Metin kaybolmaz."""
    joined: list[tuple[str, str]] = []
    waiting = ""
    for heading, text in sections:
        text = waiting + text
        waiting = ""
        if len(text.strip()) < _MIN_SECTION:
            waiting = text + "\n"
        else:
            joined.append((heading, text))
    if waiting and joined:
        heading, text = joined[-1]
        joined[-1] = (heading, f"{text}\n{waiting}")
    elif waiting:
        joined.append((sections[-1][0], waiting))
    return joined


def _is_numbered_title(line: str) -> bool:
    """ "1.3. Temel İlkeler" başlıktır; "1.3.2. Öğretim üyeliğine yükseltilme ve …" ise satırı
    bölünmüş bir paragraftır. Ayrım: başlıkta uzun kelimelerin çoğu büyük harfle başlar."""
    words = [w for w in line.split() if len(w) > 3]
    return _is_title(line) and sum(w[0].isupper() for w in words) * 2 > len(words)


class ArticleChunker:
    """Mevzuat için: önce madde sınırından, uzun madde fıkra ve bent sınırından bölünür.

    Parça yine bir sayfadan taşmaz (atıftaki sayfa doğru kalsın). Madde sonraki sayfada
    sürüyorsa başlığı oradaki parçaya da yazılır. Maddesi olmayan belgede numaralı başlıklar
    ("2.1. …") ve tablo adları başlık olur; hiçbiri yoksa başlık boş kalır.
    """

    uses_titles = True

    def __init__(self, size: int = 1200, overlap: int = 100) -> None:
        self.size = size
        self.overlap = overlap
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=size,
            chunk_overlap=overlap,
            separators=_ARTICLE_SEPARATORS,
            is_separator_regex=True,
        )

    @property
    def name(self) -> str:
        return f"article-{self.size}-{self.overlap}"

    def split(self, pages: list[Page]) -> list[Chunk]:
        chunks: list[Chunk] = []
        heading = ""
        for page in pages:
            sections, heading = self._sections(page.text, heading)
            for section_heading, section in _join_short(sections):
                for text in self._splitter.split_text(section):
                    if any(c.isalpha() for c in text):  # yalnız sayfa numarası kalan parça atılır
                        chunks.append(Chunk(len(chunks) + 1, page.number, text, section_heading))
        return chunks

    @staticmethod
    def _sections(text: str, heading: str) -> tuple[list[tuple[str, str]], str]:
        """(başlık, metin) bölümleri ve sayfa sonunda geçerli olan başlık."""
        sections: list[tuple[str, str]] = []
        lines: list[str] = []

        def close() -> None:
            if lines:
                sections.append((heading, "\n".join(lines)))
                lines.clear()

        for line in text.split("\n"):
            if article := _ARTICLE.match(line):
                # Mevzuatta madde adı, "MADDE n" satırının bir üstünde yazar.
                title = lines.pop().strip() if lines and _is_title(lines[-1]) else ""
                close()
                heading = " ".join(article.group(1).split()) + (f" – {title}" if title else "")
                if title:
                    lines.append(title)
            elif table := _TABLE.match(line):
                close()
                heading = f"{table.group(1)} – {table.group(2).strip()}"[:_MAX_TITLE]
            elif _PART.match(line):
                close()
                heading = ""
            elif capitals := _CAPITALS.match(line):
                close()
                heading = f"{capitals.group(1)}. {capitals.group(2).strip()}"
            elif (number := _NUMBERED.match(line)) and _is_numbered_title(number.group(2)):
                close()
                heading = f"{number.group(1)} {number.group(2).strip()}"
            lines.append(line)
        close()
        return sections, heading


def build_chunker(name: str, size: int, overlap: int) -> Chunker:
    """Ayardaki ada göre parçalayıcı: "article" ya da `CHUNKER_PRESETS`'ten biri."""
    if name == "article":
        return ArticleChunker(size, overlap)
    return RecursiveChunker(size, overlap, name)
