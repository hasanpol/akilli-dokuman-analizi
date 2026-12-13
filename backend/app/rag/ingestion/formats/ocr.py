"""OCR: resimdeki yazıyı okuma (F10.2, PLAN K-31).

PyMuPDF'in içinde Tesseract gömülü gelir; ayrı bir program kurulmaz. Gereken tek şey dil
dosyalarıdır (tur.traineddata, eng.traineddata). `scripts/setup-ocr.ps1` bunları
C:\\AI\\tessdata'ya indirir. Klasör yoksa OCR "kapalı" sayılır: metinli dosyalar yine okunur,
yalnız resim olan sayfalar için kullanıcıya ne yapacağı söylenir.

Hangi sayfa OCR'lanır? (`needs_ocr`)
  - Sayfada hemen hiç harf yoksa ama görüntü varsa: taranmış sayfa.
  - Sayfanın metni çoğunlukla okunamayan karakterlerden oluşuyorsa: yazı tipi kodlaması bozuk
    PDF (kopyalayınca anlamsız işaretler çıkan türden). Bu sayfa da resim gibi okunur.
Metni düzgün olan sayfaya OCR yapılmaz: hem yavaştır hem de gerçek metinden daha kötü okur.
"""

import atexit
import logging
import os
import re
import threading
import unicodedata
from collections.abc import Callable, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import pymupdf

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class OcrEngine:
    tessdata_dir: Path | None
    languages: str = "tur+eng"
    dpi: int = 300

    @property
    def available(self) -> bool:
        """Dil dosyalarının hepsi yerinde mi?"""
        if self.tessdata_dir is None:
            return False
        return all(
            (self.tessdata_dir / f"{lang}.traineddata").is_file()
            for lang in self.languages.split("+")
        )

    def _read(self, page: pymupdf.Page, dpi: int, turn: int = 0) -> str:
        """Sayfanın görüntüsünü (gerekirse döndürerek) çizer ve görüntüyü OCR'lar.

        Döndürme sayfaya değil görüntüye uygulanır: sayfa `set_rotation` ile döndürülünce
        OCR metninin koordinatları sayfa dışına düşüp kırpılıyordu (F10.2'de bulundu).
        """
        assert self.tessdata_dir is not None
        matrix = pymupdf.Matrix(dpi / 72, dpi / 72).prerotate(turn)
        pixmap = page.get_pixmap(matrix=matrix, alpha=False)
        ocr_pdf = pixmap.pdfocr_tobytes(language=self.languages, tessdata=str(self.tessdata_dir))
        with pymupdf.open(stream=ocr_pdf, filetype="pdf") as result:
            return str(result[0].get_text())

    def read_page(self, page: pymupdf.Page, dpi: int | None = None) -> str:
        """Sayfayı resim olarak okur. `dpi`: görüntüden gelen sayfalarda görüntünün kendi
        çözünürlüğünü korumak için verilir.

        Yön düzeltme: yan ya da ters taranmış sayfada Tesseract anlamsız harf yığını okur.
        Okunan metin doğal kelimeye benzemiyorsa görüntü 90°, 180°, 270° döndürülüp yeniden
        okunur; en çok doğal kelime çıkaran yön seçilir. Düz sayfada ek maliyet yoktur.
        """
        dpi = dpi or self.dpi
        text = self._read(page, dpi)
        if word_quality(text) >= 0.7 or letter_count(text) < 10:
            return text
        best_text, best_words = text, natural_words(text)
        for turn in (90, 180, 270):
            candidate = self._read(page, dpi, turn)
            words = natural_words(candidate)
            logger.debug("OCR yön %d: %d kelime, kalite %.2f", turn, words, word_quality(candidate))
            if words > best_words:
                best_text, best_words = candidate, words
            if best_text is candidate and word_quality(candidate) >= 0.85:
                break
        if best_text is not text:
            logger.info("OCR yön düzeltmesi uygulandı (%d doğal kelime)", best_words)
        return best_text


# ---------------------------------------------------------------- paralel OCR (F11.3)
# Tesseract tek çekirdek kullanır; PyMuPDF de iş parçacıkları arasında paylaşılamaz. Bu yüzden
# çok sayfalı taramada sayfalar ayrı süreçlerde okunur. Süreç açmak Windows'ta ~1 sn sürdüğü
# için havuz bir kez açılır ve uygulama boyunca yaşar; az sayfada havuz hiç kullanılmaz.
PARALLEL_MIN_PAGES = 3
_pool: ProcessPoolExecutor | None = None
_pool_lock = threading.Lock()


def ocr_workers() -> int:
    """Çekirdeklerin yarısı (en az 1, en çok 4): arayüz ve Ollama'ya da yer kalsın."""
    return max(1, min(4, (os.cpu_count() or 2) // 2))


def _shared_pool() -> ProcessPoolExecutor:
    global _pool
    with _pool_lock:
        if _pool is None:
            _pool = ProcessPoolExecutor(max_workers=ocr_workers())
            atexit.register(_pool.shutdown, wait=False, cancel_futures=True)
        return _pool


def _ping() -> int:
    return os.getpid()


def prewarm_pool() -> int:
    """Havuzun süreçlerini önceden açar (açılış ısınmasında, F11.2). Soğuk havuzda 4 sayfalık
    tarama 3,6 sn, sıcak havuzda 1,4 sn (F11.3 ölçümü). Dönen değer: açık süreç sayısı."""
    pool = _shared_pool()
    return len({f.result() for f in [pool.submit(_ping) for _ in range(ocr_workers() * 2)]})


def _read_pdf_page(data: bytes, index: int, engine: "OcrEngine") -> str:
    """Süreç havuzunda çalışır: PDF'i kendisi açar, tek sayfayı okur."""
    with pymupdf.open(stream=data, filetype="pdf") as document:
        return engine.read_page(document[index])


def read_pdf_pages(
    data: bytes,
    indices: Sequence[int],
    engine: "OcrEngine",
    progress: Callable[[int, int], None],
) -> dict[int, str]:
    """Verilen sayfaları OCR'lar: {sayfa sırası: metin}. `progress(biten, toplam)` her sayfa
    bitince çağrılır. Az sayfada (ya da tek çekirdekte) aynı süreçte sırayla okur."""
    if len(indices) < PARALLEL_MIN_PAGES or ocr_workers() == 1:
        out: dict[int, str] = {}
        with pymupdf.open(stream=data, filetype="pdf") as document:
            for done, i in enumerate(indices, start=1):
                out[i] = engine.read_page(document[i])
                progress(done, len(indices))
        return out
    pool = _shared_pool()
    futures = {i: pool.submit(_read_pdf_page, data, i, engine) for i in indices}
    out = {}
    for done, i in enumerate(indices, start=1):
        out[i] = futures[i].result()
        progress(done, len(indices))
    return out


def letter_count(text: str) -> int:
    return sum(1 for ch in text if ch.isalnum())


_LOWER = "a-zçğıöşüâîû"
_UPPER = "A-ZÇĞİÖŞÜÂÎÛ"
# Doğal yazılmış kelime: tamamı küçük, baş harfi büyük ya da tamamı büyük; Türkçe kesme işaretli
# ek olabilir ("Adana'dadır"). Ters okunmuş sayfadaki "yijAe", "SLUSS)ZOS" bu kalıba uymaz.
_NATURAL = re.compile(rf"^(?:[{_UPPER}]?[{_LOWER}]+|[{_UPPER}]{{2,}})(?:['’][{_LOWER}{_UPPER}]+)?$")
_EDGE_PUNCT = "\"'“”‘’«»()[].,;:!?-–"
_VOWELS = set("aeıioöuüâîûAEIİOÖUÜÂÎÛ")


def _count_natural(text: str) -> tuple[int, int]:
    """(doğal kelime sayısı, harf içeren parça sayısı)."""
    tokens = [token for token in text.split() if any(ch.isalpha() for ch in token)]
    words = 0
    for token in tokens:
        core = token.strip(_EDGE_PUNCT)
        if len(core) >= 2 and _NATURAL.match(core) and any(ch in _VOWELS for ch in core):
            words += 1
    return words, len(tokens)


def natural_words(text: str) -> int:
    return _count_natural(text)[0]


def word_quality(text: str) -> float:
    """Metnin ne kadarı doğal kelimeye benziyor (0–1)? Harf içeren parçaların kaçı en az iki
    harfli, ünlü içeren ve büyük/küçük harf düzeni doğal bir kelime. Hiç harf içermeyen
    parçalar (sayılar, işaretler) hesaba katılmaz: sayı tablosu düşük puan almasın."""
    words, total = _count_natural(text)
    return words / total if total else 0.0


def garbled_ratio(text: str) -> float:
    """Okunamayan karakterlerin oranı: yerine-koyma karakteri (U+FFFD), özel kullanım alanı
    (yazı tipine özel, anlamsız) ve kontrol karakterleri. Boşluklar sayılmaz."""
    visible = [ch for ch in text if not ch.isspace()]
    if not visible:
        return 0.0
    bad = sum(
        1 for ch in visible if ch == "\ufffd" or unicodedata.category(ch) in ("Co", "Cc", "Cn")
    )
    return bad / len(visible)


def needs_ocr(page: pymupdf.Page, text: str, min_chars: int) -> bool:
    if letter_count(text) < min_chars:
        # Görüntüsüz boş sayfa (ör. bilerek boş bırakılmış) OCR'lanmaz.
        return bool(page.get_images(full=False))
    return len(text.strip()) >= 40 and garbled_ratio(text) > 0.3
