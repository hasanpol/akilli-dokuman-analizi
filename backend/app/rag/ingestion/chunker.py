"""Parçalama (F1.3).

Chunker bir "strateji arayüzü"dür: F2'de cümle ya da MADDE farkındalıklı parçalayıcılar
aynı arayüzle eklenip ölçülecek. Şimdilik tek strateji var: v1'in parçalayıcısı.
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


class RecursiveChunker:
    """v1'in parçalayıcısı: RecursiveCharacterTextSplitter, varsayılan 500 karakter, 50 örtüşme.

    Her sayfa ayrı bölünür (bir parça iki sayfaya yayılmaz); v1'deki split_documents de
    sayfa sayfa çalışıyordu. Parça sırası (index) 1'den başlar ve doküman boyunca artar.
    """

    def __init__(self, size: int = 500, overlap: int = 50) -> None:
        self.size = size
        self.overlap = overlap
        self._splitter = RecursiveCharacterTextSplitter(chunk_size=size, chunk_overlap=overlap)

    @property
    def name(self) -> str:
        return f"recursive-{self.size}-{self.overlap}"

    def split(self, pages: list[Page]) -> list[Chunk]:
        chunks: list[Chunk] = []
        for page in pages:
            for text in self._splitter.split_text(page.text):
                chunks.append(Chunk(index=len(chunks) + 1, page=page.number, text=text))
        return chunks
