"""Doküman işleme: okuma → temizlik → parçalama. Parmak izi tekilleştirme içindir.

F10: `formats.convert` her biçimi (PDF, taranmış, Word, PowerPoint, Excel, metin, görüntü)
önizleme PDF'i + sayfa metinlerine çevirir. `load_pdf` v2.0'ın PDF okuyucusudur; metinli PDF'te
`convert` ile birebir aynı sonucu verir.
"""

from app.rag.ingestion.chunker import Chunker, RecursiveChunker
from app.rag.ingestion.cleaner import clean_pages
from app.rag.ingestion.fingerprint import fingerprint
from app.rag.ingestion.formats import SUPPORTED_EXTENSIONS, ConvertOptions, Converted, convert
from app.rag.ingestion.loader import load_pdf

__all__ = [
    "SUPPORTED_EXTENSIONS",
    "Chunker",
    "ConvertOptions",
    "Converted",
    "RecursiveChunker",
    "clean_pages",
    "convert",
    "fingerprint",
    "load_pdf",
]
