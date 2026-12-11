"""F1.2: hata türleri, Türkçe mesajlar ve Ollama hata eşlemesi."""

import logging
from pathlib import Path

import pytest

from app.core.errors import (
    AppError,
    DocumentExistsError,
    ModelMissingError,
    OllamaUnavailableError,
    PdfEncryptedError,
    PdfNoTextError,
    PdfUnreadableError,
    ProviderError,
    map_ollama_error,
)
from app.core.logging import configure_logging


@pytest.mark.parametrize(
    ("error_cls", "code", "status", "phrase"),
    [
        (PdfUnreadableError, "PDF_UNREADABLE", 422, "bozuk"),
        (PdfEncryptedError, "PDF_ENCRYPTED", 422, "parolalı"),
        (PdfNoTextError, "PDF_NO_TEXT", 422, "Taranmış"),
        (DocumentExistsError, "DOCUMENT_EXISTS", 409, "zaten kütüphanede"),
        (OllamaUnavailableError, "OLLAMA_UNAVAILABLE", 503, "Ollama çalışmıyor"),
        (ProviderError, "PROVIDER_ERROR", 502, "Quit Ollama"),
    ],
)
def test_hata_kodu_durumu_ve_mesaji(
    error_cls: type[AppError], code: str, status: int, phrase: str
) -> None:
    err = error_cls(detail="teknik ayrıntı")
    assert err.code == code
    assert err.http_status == status
    assert phrase in err.user_message
    assert err.to_dict() == {"code": code, "message": err.user_message, "detail": "teknik ayrıntı"}


def test_model_eksik_mesaji_pull_komutunu_icerir() -> None:
    err = ModelMissingError("ministral-3:3b")
    assert err.http_status == 503
    assert "ollama pull ministral-3:3b" in err.user_message


class _FakeResponseError(Exception):
    """ollama.ResponseError'ın yerine geçen sahte hata (status_code özelliği var)."""

    def __init__(self, message: str, status_code: int) -> None:
        super().__init__(message)
        self.status_code = status_code


class ConnectError(Exception):
    """httpx.ConnectError ile aynı adı taşıyan sahte hata."""


def test_baglanti_hatasi_ollama_kapali_olur() -> None:
    assert isinstance(map_ollama_error(ConnectionError("refused")), OllamaUnavailableError)
    assert isinstance(map_ollama_error(ConnectError("refused")), OllamaUnavailableError)


def test_404_model_adini_hata_metninden_okur() -> None:
    exc = _FakeResponseError("model 'embeddinggemma' not found", 404)
    err = map_ollama_error(exc, model_name="varsayilan")
    assert isinstance(err, ModelMissingError)
    assert err.model_name == "embeddinggemma"


def test_404_ad_bulunamazsa_verilen_ad_kullanilir() -> None:
    err = map_ollama_error(_FakeResponseError("not found", 404), model_name="ministral-3:8b")
    assert isinstance(err, ModelMissingError)
    assert err.model_name == "ministral-3:8b"


def test_diger_hatalar_genel_saglayici_hatasi_olur() -> None:
    err = map_ollama_error(_FakeResponseError("server busy", 500))
    assert isinstance(err, ProviderError)
    assert "server busy" in err.detail


def test_uygulama_hatasi_oldugu_gibi_doner() -> None:
    original = PdfEncryptedError()
    assert map_ollama_error(original) is original


def test_gunluk_dosyaya_yazilir(tmp_path: Path) -> None:
    configure_logging(tmp_path)
    logging.getLogger("ada.test").info("deneme kaydı ğüşıöç")
    for handler in logging.getLogger().handlers:
        handler.flush()
    assert "deneme kaydı ğüşıöç" in (tmp_path / "app.log").read_text(encoding="utf-8")
    configure_logging(None)  # dosya işleyicisini kapat (Windows dosyayı kilitlemesin)
