"""Word ve PowerPoint dosyalarının içindeki resimlerdeki yazıyı okur (F10.2).

Sunumlarda ve raporlarda tablo ya da metin çoğu zaman ekran görüntüsü olarak durur; bunlar
okunmazsa bilgi kaybolur. Küçük resimler (logo, simge) atlanır; dosya başına en fazla
`max_ocr_images` resim okunur (süre sınırı). OCR kurulu değilse sessizce atlanır ve not düşülür.
"""

import io
import logging

import pymupdf
from PIL import Image

from app.rag.ingestion.formats.base import ConvertOptions
from app.rag.ingestion.formats.image import images_to_pdf, ocr_dpi
from app.rag.ingestion.formats.ocr import OcrEngine, letter_count

logger = logging.getLogger(__name__)

MIN_PIXELS = 120_000  # ~400×300; daha küçük resim (logo, simge) OCR'lanmaz


class ImageReader:
    """Bir dosyadaki resimleri sırayla okur; sayaçları not için tutar."""

    def __init__(self, options: ConvertOptions) -> None:
        self.ocr = OcrEngine(options.tessdata_dir, options.ocr_languages, options.ocr_dpi)
        self.budget = options.max_ocr_images
        self.read = 0  # yazısı okunan resim
        self.skipped = 0  # OCR kapalı ya da sınır dolu olduğu için atlanan büyük resim
        self._seen: dict[int, str] = {}  # aynı resim (logo) tekrar okunmasın

    def text_of(self, blob: bytes) -> str:
        key = hash(blob)
        if key in self._seen:
            return ""  # aynı resim ikinci kez: metni zaten bir kez eklendi
        try:
            image = Image.open(io.BytesIO(blob))
            if image.width * image.height < MIN_PIXELS:
                return ""
            image.load()
        except Exception:  # WMF/EMF gibi açılamayan vektör resimler
            return ""
        if not self.ocr.available or self.read >= self.budget:
            self.skipped += 1
            return ""
        frame = image.convert("RGB") if image.mode not in ("RGB", "L") else image
        try:
            doc = pymupdf.open(stream=images_to_pdf([frame]), filetype="pdf")
            text = self.ocr.read_page(doc[0], ocr_dpi(frame)).strip()
            doc.close()
        except Exception:
            logger.exception("Resim OCR'ı başarısız")
            return ""
        self.read += 1
        self._seen[key] = text
        return text if letter_count(text) >= 8 else ""

    def notes(self) -> list[str]:
        out = []
        if self.read:
            out.append(f"{self.read} resimdeki yazı OCR ile okundu.")
        if self.skipped and not self.ocr.available:
            out.append(
                f"{self.skipped} büyük resim OCR kurulu olmadığı için okunamadı "
                "(scripts\\setup-ocr.ps1)."
            )
        elif self.skipped:
            out.append(f"{self.skipped} resim süre sınırı nedeniyle OCR'lanmadı.")
        return out
