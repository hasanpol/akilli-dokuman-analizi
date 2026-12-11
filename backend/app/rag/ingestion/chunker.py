"""Parçalama (F1.3, F2.5).

Chunker bir "strateji arayüzü"dür. `RecursiveChunker` ayırıcı ön ayarlarıyla çalışır:
  - recursive: v1'in parçalayıcısı (LangChain varsayılan ayırıcıları: "\n\n", "\n", " ", "").
  - sentence:  önce paragraf (araya boşluk girmiş boş satırlar dahil), sonra cümle sonu,
               sonra satır. PDF'teki boş satırlar çoğu zaman "\n \n" biçiminde geliyor ve
               v1 ayırıcısı bunları paragraf sınırı olarak görmüyordu.
  - structure: sentence + mevzuat yapısı: numaralı fıkra "(2) " ve bent "a) " başları.
Hangisinin varsayılan olacağına F2.5 ölçümü karar verir.
"""

from typing import Protocol

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.rag.types import Chunk, Page


class Chunker(Protocol):
    """Her parçalayıcının uyduğu arayüz."""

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
