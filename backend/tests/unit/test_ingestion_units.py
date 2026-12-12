"""F1.3: PDF okuma, temizlik, parçalama ve parmak izi (v1 eşdeğerliği dahil)."""

import hashlib
from pathlib import Path

import pytest

from app.core.errors import PdfEncryptedError, PdfUnreadableError
from app.rag.ingestion import RecursiveChunker, clean_pages, fingerprint, load_pdf
from app.rag.ingestion.cleaner import clean_text
from app.rag.types import Page

# ---------------- v1 eşdeğerliği ----------------


def test_deneme_pdf_v1_ile_ayni_18_parca(deneme_pdf: bytes) -> None:
    pages = load_pdf(deneme_pdf)
    assert len(pages) == 4
    assert len(RecursiveChunker().split(pages)) == 18


def test_isg_kanunu_v1_ile_ayni_168_parca(isg_pdf: bytes) -> None:
    pages = load_pdf(isg_pdf)
    assert len(pages) == 28
    chunks = RecursiveChunker().split(pages)
    assert len(chunks) == 168
    assert [c.index for c in chunks] == list(range(1, 169))
    assert all(c.char_count <= 500 for c in chunks)
    assert chunks[0].page == 1
    assert chunks[-1].page == 28


def test_parmak_izi_v1_formulu_ile_ayni(deneme_pdf: bytes) -> None:
    assert fingerprint(deneme_pdf) == hashlib.sha256(deneme_pdf).hexdigest()[:16]
    assert len(fingerprint(deneme_pdf)) == 16


# ---------------- uç durumlar ----------------


def test_bozuk_pdf_okunamaz_hatasi(edge_case_dir: Path) -> None:
    with pytest.raises(PdfUnreadableError):
        load_pdf((edge_case_dir / "bozuk.pdf").read_bytes())


def test_sifreli_pdf_parola_hatasi(edge_case_dir: Path) -> None:
    with pytest.raises(PdfEncryptedError):
        load_pdf((edge_case_dir / "sifreli.pdf").read_bytes())


def test_taranmis_pdf_sayfalari_bos_parca_cikmaz(edge_case_dir: Path) -> None:
    pages = load_pdf((edge_case_dir / "taranmis.pdf").read_bytes())
    assert len(pages) == 4
    assert RecursiveChunker().split(pages) == []


def test_pdf_olmayan_icerik_okunamaz() -> None:
    """Uzantısı .pdf ama içeriği HTML/metin olan dosya (PyMuPDF bunu 'açabiliyor')."""
    for data in (b"<html><body>degil</body></html>", "düz metin".encode()):
        with pytest.raises(PdfUnreadableError):
            load_pdf(data)


def test_bos_bayt_okunamaz() -> None:
    with pytest.raises(PdfUnreadableError):
        load_pdf(b"")


# ---------------- parçalayıcı ----------------


def test_parcalayici_adi_ayarlari_icerir() -> None:
    assert RecursiveChunker(300, 30).name == "recursive-300-30"


def test_parca_iki_sayfaya_yayilmaz() -> None:
    pages = [Page(1, "a" * 300), Page(2, "b" * 300)]
    chunks = RecursiveChunker(500, 50).split(pages)
    assert [(c.page, set(c.text)) for c in chunks] == [(1, {"a"}), (2, {"b"})]


# ---------------- temizleyici ----------------


def test_none_modu_metne_dokunmaz() -> None:
    text = "sağ-\nlık   güvenliği\n\n\n\nMADDE 1"
    assert clean_text(text, "none") == text


def test_basic_modu_tire_bosluk_ve_bos_satir_duzeltir() -> None:
    text = "iş sağ-\nlığı  ve\tgüvenliği  \n\n\n\nMADDE 1 "
    assert clean_text(text, "basic") == "iş sağlığı ve güvenliği\n\nMADDE 1"


def test_basic_modu_nfc_normalize_eder() -> None:
    decomposed = "ğ"  # g + birleşik kısa işareti (ayrışık)
    assert clean_text(decomposed, "basic") == "ğ"  # ğ (birleşik tek karakter)


def test_madde_numarasindaki_tire_korunur() -> None:
    assert clean_text("4857 - 6331 sayılı", "basic") == "4857 - 6331 sayılı"


def test_bilinmeyen_mod_hata_verir() -> None:
    with pytest.raises(ValueError):
        clean_text("x", "agresif")


def test_clean_pages_sayfa_numaralarini_korur() -> None:
    pages = clean_pages([Page(3, "a  b"), Page(4, "c")], "basic")
    assert [(p.number, p.text) for p in pages] == [(3, "a b"), (4, "c")]
