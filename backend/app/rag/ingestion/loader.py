"""PDF okuma (F1.3). v1'deki pdf_oku'nun karşılığı.

PyMuPDF her sayfanın metnini çıkarır. Bozuk ve parolalı dosyalar, kullanıcıya ne yapacağını
söyleyen hatalarla reddedilir. Metinsiz (taranmış) PDF burada hata DEĞİLDİR: sayfalar boş
döner, "parça çıkmadı" kararı doküman işleme servisinde verilir.
"""

import pymupdf

from app.core.errors import PdfEncryptedError, PdfUnreadableError
from app.rag.types import Page


def load_pdf(data: bytes) -> list[Page]:
    """PDF'in baytlarını alır, her sayfayı numarası ve metniyle döndürür."""
    try:
        document = pymupdf.open(stream=data, filetype="pdf")
    except Exception as exc:  # PyMuPDF bozuk dosyada farklı hata türleri verebiliyor
        raise PdfUnreadableError(detail=f"{type(exc).__name__}: {exc}") from exc
    try:
        if not document.is_pdf:
            # PyMuPDF içeriğe bakıp HTML/metin dosyasını da açabiliyor (F4.3'te bulundu):
            # uzantısı .pdf olan bir web sayfası 1 sayfalık "PDF" sanılıyordu.
            raise PdfUnreadableError(detail=f"PDF değil: {document.metadata.get('format', '?')}")
        if document.needs_pass:
            raise PdfEncryptedError()
        return [
            Page(number=number, text=page.get_text())
            for number, page in enumerate(document, start=1)
        ]
    finally:
        document.close()
