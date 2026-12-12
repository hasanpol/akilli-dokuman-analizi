"""Ortak şemalar."""

from pydantic import BaseModel, Field


class ErrorOut(BaseModel):
    """Bütün hata yanıtlarının gövdesi (PLAN §4.6)."""

    code: str = Field(description="Makinenin okuyacağı sabit kod, ör. PDF_ENCRYPTED")
    message: str = Field(description="Kullanıcıya gösterilecek Türkçe mesaj")
    detail: str = Field(default="", description="Teknik ayrıntı (geliştirici için)")


# Her router'a eklenir: OpenAPI belgesinde hata yanıtının biçimi görünsün.
ERROR_RESPONSES: dict[int | str, dict[str, object]] = {
    "default": {"model": ErrorOut, "description": "Hata (kod + Türkçe mesaj)"}
}
