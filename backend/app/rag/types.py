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
