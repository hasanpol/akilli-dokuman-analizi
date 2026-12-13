"""Görüntü okuyucusu (F10.2): PNG, JPG, TIFF (çok sayfalı), BMP, GIF, WebP → OCR.

Yol: Pillow görüntüyü açar → telefon fotoğrafının yönü EXIF bilgisinden düzeltilir (yan
çekilmiş fotoğraf OCR'da okunamaz) → her kare bir PDF sayfası olur → sayfa OCR'lanır.
Önizleme PDF'i bu sayfalardır.

Çözünürlük: sayfa, görüntü 200 dpi taranmış gibi boyutlandırılır ve OCR görüntünün kendi
piksel sayısıyla yapılır (gereksiz büyütme yok). Çok küçük görüntüler (ör. ekran görüntüsünden
kesilmiş bir satır) OCR için büyütülür, çok büyükler (ör. 48 MP fotoğraf) küçültülür.
"""

import io

import pymupdf
from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.errors import DocumentUnreadableError, OcrUnavailableError
from app.rag.ingestion.formats.base import Converted, ConvertOptions, ProgressCallback
from app.rag.ingestion.formats.ocr import OcrEngine
from app.rag.types import Page

PAGE_DPI = 200
MAX_SIDE = 4000  # piksel; daha büyük görüntü bu boya küçültülür
MIN_SIDE = 1400  # piksel; daha küçük görüntü OCR'da bu boya kadar büyütülerek okunur
MAX_FRAMES = 300  # çok sayfalı TIFF için üst sınır
Image.MAX_IMAGE_PIXELS = 200_000_000  # "sıkıştırma bombası" koruması (Pillow)


def _frames(data: bytes) -> list[Image.Image]:
    try:
        image = Image.open(io.BytesIO(data))
        image.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise DocumentUnreadableError(detail=f"görüntü açılamadı: {exc}") from exc
    frames: list[Image.Image] = []
    count = min(getattr(image, "n_frames", 1), MAX_FRAMES)
    for index in range(count):
        image.seek(index)
        frame = ImageOps.exif_transpose(image.copy()) or image.copy()
        if frame.mode not in ("RGB", "L"):
            frame = frame.convert("RGB")
        if max(frame.size) > MAX_SIDE:
            frame.thumbnail((MAX_SIDE, MAX_SIDE))
        frames.append(frame)
    return frames


def images_to_pdf(frames: list[Image.Image]) -> bytes:
    doc = pymupdf.open()
    for frame in frames:
        buffer = io.BytesIO()
        frame.save(buffer, format="PNG")
        width, height = frame.size
        page = doc.new_page(width=width * 72 / PAGE_DPI, height=height * 72 / PAGE_DPI)
        page.insert_image(page.rect, stream=buffer.getvalue())
    data: bytes = doc.tobytes(garbage=3, deflate=True)
    doc.close()
    return data


def ocr_dpi(frame: Image.Image) -> int:
    """Görüntünün kendi piksel boyunu verecek dpi; küçük görüntülerde büyütme payıyla."""
    longest = max(frame.size)
    scale = max(1.0, MIN_SIDE / longest)
    return round(PAGE_DPI * min(scale, 3.0))


def convert_image(data: bytes, options: ConvertOptions, progress: ProgressCallback) -> Converted:
    ocr = OcrEngine(options.tessdata_dir, options.ocr_languages, options.ocr_dpi)
    if not ocr.available:
        raise OcrUnavailableError(detail="görüntü dosyası")
    frames = _frames(data)
    pdf = images_to_pdf(frames)
    doc = pymupdf.open(stream=pdf, filetype="pdf")
    try:
        pages: list[Page] = []
        for i, page in enumerate(doc):
            progress((i + 1) / (len(frames) + 1), f"OCR: sayfa {i + 1} / {len(frames)}")
            pages.append(Page(number=i + 1, text=ocr.read_page(page, ocr_dpi(frames[i]))))
    finally:
        doc.close()
    notes = [f"Görüntü dosyası: {len(pages)} sayfa OCR ile okundu."]
    return Converted("image", pdf, pages, ocr_pages=[p.number for p in pages], notes=notes)
