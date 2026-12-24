"""RAG çekirdeğinin ortak veri tipleri."""

from dataclasses import dataclass
from pathlib import PurePath


@dataclass(frozen=True)
class Page:
    """PDF'in bir sayfası: 1'den başlayan sayfa numarası ve sayfanın düz metni."""

    number: int
    text: str
    # False: yalnız önizlemede görünür, vektöre çevrilmez (büyük tablonun satırları, F16.2)
    searchable: bool = True


@dataclass(frozen=True)
class Chunk:
    """Aramada kullanılan metin parçası.

    index: parçanın doküman içindeki sırası (1, 2, 3, ...; v1'deki parca_no)
    page:  parçanın geldiği sayfa
    heading: parçanın ait olduğu madde ("MADDE 6 – Dersler"); bilinmiyorsa boş (F13.6)
    """

    index: int
    page: int
    text: str
    heading: str = ""

    @property
    def char_count(self) -> int:
        return len(self.text)


@dataclass(frozen=True)
class StoredChunk:
    """Kütüphanede saklanan bir parça: hangi dokümandan, hangi sayfadan geldiği bilgisiyle."""

    chunk_id: str  # "<doküman_id>_<parça_no>" (v1 biçimi)
    document_id: str
    filename: str
    page: int
    chunk_index: int
    text: str
    heading: str = ""

    @property
    def title(self) -> str:
        """Parçanın nereden geldiği: "Yaz Öğretimi Yönergesi | MADDE 6 – Dersler"."""
        return chunk_title(self.filename, self.heading)


def chunk_title(filename: str, heading: str) -> str:
    """Belge adı (uzantısız) ve varsa madde başlığı. Embedding ve sözcük aramasında kullanılır."""
    stem = PurePath(filename).stem
    return f"{stem} | {heading}" if heading else stem


@dataclass(frozen=True)
class ScoredChunk:
    """Aramanın bulduğu parça.

    score: büyük olan daha iyi. Yoğun (dense) aramada kosinüs benzerliği (-1..1); hibrit
           aramada birleştirme skoru. Yöntemler arasında karşılaştırılmaz, yalnız sıralar.
    """

    chunk: StoredChunk
    score: float
