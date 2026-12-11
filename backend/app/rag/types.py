"""RAG çekirdeğinin ortak veri tipleri."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Page:
    """PDF'in bir sayfası: 1'den başlayan sayfa numarası ve sayfanın düz metni."""

    number: int
    text: str


@dataclass(frozen=True)
class Chunk:
    """Aramada kullanılan metin parçası.

    index: parçanın doküman içindeki sırası (1, 2, 3, ...; v1'deki parca_no)
    page:  parçanın geldiği sayfa
    """

    index: int
    page: int
    text: str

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


@dataclass(frozen=True)
class ScoredChunk:
    """Aramanın bulduğu parça.

    score: büyük olan daha iyi. Yoğun (dense) aramada kosinüs benzerliği (-1..1); hibrit
           aramada birleştirme skoru. Yöntemler arasında karşılaştırılmaz, yalnız sıralar.
    """

    chunk: StoredChunk
    score: float
