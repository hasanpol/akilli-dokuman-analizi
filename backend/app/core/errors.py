"""Uygulamanın hata türleri (F1.2).

Her hata üç şey taşır:
  code         : makinenin okuyacağı sabit kod (API yanıtında ve arayüzde kullanılır)
  http_status  : API'nin döndüreceği HTTP durum kodu
  user_message : kullanıcıya gösterilecek, ne yapacağını söyleyen Türkçe mesaj
Teknik ayrıntı (detail) yalnızca günlüğe ve geliştirici görünümüne gider.

Mesajlar v1'den (Kod/rag.py, Kod/arayuz.py) birebir taşındı.
"""

import re


class AppError(Exception):
    """Bütün uygulama hatalarının atası."""

    code = "INTERNAL_ERROR"
    http_status = 500
    default_message = "Beklenmeyen bir hata oluştu. Tekrar dene; sürerse uygulamayı yeniden başlat."

    def __init__(self, detail: str = "", user_message: str | None = None) -> None:
        self.detail = detail
        self.user_message = user_message or self.default_message
        super().__init__(f"{self.code}: {self.user_message}" + (f" ({detail})" if detail else ""))

    def to_dict(self) -> dict[str, str]:
        """API hata yanıtının gövdesi: {"code", "message", "detail"}."""
        return {"code": self.code, "message": self.user_message, "detail": self.detail}


# ---------------- Doküman hataları ----------------


class PdfUnreadableError(AppError):
    code = "PDF_UNREADABLE"
    http_status = 422
    default_message = "Bu PDF açılamadı. Dosya bozuk ya da gerçek bir PDF değil."


class PdfEncryptedError(AppError):
    code = "PDF_ENCRYPTED"
    http_status = 422
    default_message = "Bu PDF parolalı. Parolasız bir kopyasını kaydedip onu yükle."


class PdfNoTextError(AppError):
    code = "PDF_NO_TEXT"
    http_status = 422
    default_message = (
        "Okunabilir metin bulunamadı. PDF boş olabilir ya da taranmış sayfalar OCR ile de "
        "okunamadı (tarama çok düşük çözünürlüklü olabilir)."
    )


class DocumentExistsError(AppError):
    code = "DOCUMENT_EXISTS"
    http_status = 409
    default_message = "Bu doküman zaten kütüphanede."


class DocumentNotFoundError(AppError):
    code = "DOCUMENT_NOT_FOUND"
    http_status = 404
    default_message = "Doküman bulunamadı. Silinmiş olabilir."


class ConversationNotFoundError(AppError):
    code = "CONVERSATION_NOT_FOUND"
    http_status = 404
    default_message = "Sohbet bulunamadı. Silinmiş olabilir."


class UnsupportedFileError(AppError):
    code = "UNSUPPORTED_FILE"
    http_status = 415
    default_message = (
        "Bu dosya biçimi desteklenmiyor. Desteklenenler: PDF, Word (.docx), "
        "PowerPoint (.pptx), Excel (.xlsx), CSV, metin (.txt, .md), HTML ve görüntüler "
        "(PNG, JPG, TIFF, BMP, GIF, WebP). LibreOffice kuruluysa .doc, .ppt, .xls, .rtf, "
        ".odt, .odp ve .ods da açılır."
    )


# ---------------- Çok biçimli doküman hataları (F10) ----------------


class DocumentUnreadableError(AppError):
    code = "DOCUMENT_UNREADABLE"
    http_status = 422
    default_message = (
        "Bu dosya açılamadı. Dosya bozuk olabilir ya da uzantısı içeriğiyle uyuşmuyor. "
        "Dosyayı kendi programında açıp yeniden kaydetmeyi dene."
    )


class DocumentEncryptedError(AppError):
    code = "DOCUMENT_ENCRYPTED"
    http_status = 422
    default_message = (
        "Bu dosya parolalı. Programında açıp parolasız bir kopyasını kaydet, onu yükle."
    )


class DocumentNoTextError(AppError):
    code = "DOCUMENT_NO_TEXT"
    http_status = 422
    default_message = "Bu dosyada okunabilir metin bulunamadı. Dosya boş olabilir."


class OcrUnavailableError(AppError):
    code = "OCR_UNAVAILABLE"
    http_status = 422
    default_message = (
        "Bu dosyadaki yazı resim olarak duruyor; okumak için OCR gerekiyor ama OCR dil dosyaları "
        "kurulu değil. Proje klasöründe şunu bir kez çalıştır, sonra dosyayı yeniden yükle: "
        "powershell -ExecutionPolicy Bypass -File scripts\\setup-ocr.ps1"
    )


class LegacyFormatError(AppError):
    code = "LEGACY_FORMAT"
    http_status = 422

    def __init__(self, extension: str, modern: str, detail: str = "") -> None:
        super().__init__(
            detail=detail,
            user_message=(
                f"Eski biçimdeki dosyalar ({extension}) için LibreOffice gerekiyor ve bu "
                f"bilgisayarda bulunamadı. Dosyayı kendi programında açıp '{modern}' olarak "
                "kaydet ve onu yükle; ya da LibreOffice'i kur."
            ),
        )


class FileTooLargeError(AppError):
    code = "FILE_TOO_LARGE"
    http_status = 413
    default_message = "Dosya çok büyük."


class JobNotFoundError(AppError):
    code = "JOB_NOT_FOUND"
    http_status = 404
    default_message = "Yükleme işi bulunamadı."


# ---------------- İstek hataları (API) ----------------


class ValidationFailedError(AppError):
    """İstek gövdesi ya da parametresi geçersiz (FastAPI doğrulaması)."""

    code = "VALIDATION_ERROR"
    http_status = 422
    default_message = "İstek geçersiz: bir alan eksik ya da yanlış biçimde."


class RouteNotFoundError(AppError):
    code = "NOT_FOUND"
    http_status = 404
    default_message = "İstenen adres bulunamadı."


# ---------------- Model / sağlayıcı hataları ----------------

OLLAMA_DOWN_MESSAGE = (
    "Ollama çalışmıyor. Başlat menüsünden Ollama'yı aç, "
    "sağ altta simgesi görünene kadar bekle, sonra tekrar dene."
)


class OllamaUnavailableError(AppError):
    code = "OLLAMA_UNAVAILABLE"
    http_status = 503
    default_message = OLLAMA_DOWN_MESSAGE


class ModelMissingError(AppError):
    code = "MODEL_MISSING"
    http_status = 503

    def __init__(self, model_name: str, detail: str = "") -> None:
        self.model_name = model_name
        super().__init__(
            detail=detail,
            user_message=(
                f"'{model_name}' modeli indirilmemiş. Bir terminal açıp şu komutu yaz, "
                f"indirme bitince tekrar dene: ollama pull {model_name}"
            ),
        )


class ProviderError(AppError):
    code = "PROVIDER_ERROR"
    http_status = 502
    default_message = (
        "Model sunucusu bir hata verdi. Ollama'yı sağ alttaki simgesinden kapatıp "
        "(Quit Ollama) Başlat menüsünden yeniden aç ve tekrar dene."
    )


class ModelStartError(AppError):
    """BİLGE'nin llama-server'ı başlatılamadı ya da hazır olmadan kapandı (F3.2)."""

    code = "MODEL_START_FAILED"
    http_status = 503
    default_message = (
        "BİLGE modeli başlatılamadı. .env'deki ADA_BILGE_MODEL_PATH ve ADA_LLAMA_SERVER_PATH "
        "yollarını kontrol et; ayrıntı data/logs/llama-server.log dosyasında."
    )


class EmbeddingUnavailableError(AppError):
    """llama.cpp embedding sunucusu (F11) yanıt vermedi."""

    code = "EMBEDDING_UNAVAILABLE"
    http_status = 503
    default_message = (
        "Metni vektöre çeviren sunucu yanıt vermedi. Uygulamayı kapatıp yeniden aç; "
        "sürerse ayrıntı data/logs/embedding-server.log dosyasında."
    )


class ModelUnavailableError(AppError):
    """Seçilen model bu bilgisayarda kullanılamıyor (dosya ya da Ollama modeli yok)."""

    code = "MODEL_UNAVAILABLE"
    http_status = 503
    default_message = "Seçilen model bu bilgisayarda kullanılamıyor."


def map_ollama_error(exc: Exception, model_name: str = "") -> AppError:
    """Ollama çağrısında çıkan bir hatayı uygulama hatasına çevirir.

    Bu katman ollama ya da httpx paketini içe aktarmaz; hatanın özelliklerine bakar:
      - bağlantı kurulamadı (ConnectionError ya da httpx'in ConnectError'ı) → Ollama kapalı
      - durum kodu 404 → model indirilmemiş (adı hata metninden okunur)
      - diğer her şey → genel sağlayıcı hatası
    """
    if isinstance(exc, AppError):
        return exc
    if isinstance(exc, ConnectionError) or type(exc).__name__ in {"ConnectError", "ConnectTimeout"}:
        return OllamaUnavailableError(detail=str(exc))
    if getattr(exc, "status_code", None) == 404:
        found = re.search(r"model ['\"]([^'\"]+)['\"] not found", str(exc))
        return ModelMissingError(found.group(1) if found else model_name, detail=str(exc))
    return ProviderError(detail=f"{type(exc).__name__}: {exc}")
