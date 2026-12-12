"""Hata işleyiciler (F4.1): her hata aynı JSON biçimine çevrilir.

    { "code": "PDF_ENCRYPTED", "message": "<Türkçe, kullanıcıya>", "detail": "<teknik>" }

Arayüz yalnız `code`'a bakarak ne yapacağına karar verir, `message`'ı olduğu gibi gösterir.
Beklenmeyen hatalarda teknik ayrıntı yanıta değil günlüğe yazılır.
"""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.errors import AppError, RouteNotFoundError, ValidationFailedError

logger = logging.getLogger(__name__)


def error_response(error: AppError) -> JSONResponse:
    return JSONResponse(status_code=error.http_status, content=error.to_dict())


async def handle_app_error(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, AppError)
    if exc.http_status >= 500:
        logger.warning("%s: %s", exc.code, exc.detail)
    return error_response(exc)


async def handle_validation_error(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    parts = []
    for item in exc.errors():
        location = ".".join(str(p) for p in item.get("loc", ()) if p != "body")
        parts.append(f"{location}: {item.get('msg', '')}")
    return error_response(ValidationFailedError(detail="; ".join(parts)))


async def handle_http_error(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)
    if exc.status_code == 404:
        return error_response(RouteNotFoundError(detail=str(exc.detail)))
    error = AppError(detail=str(exc.detail), user_message="İstek işlenemedi.")
    error.code = f"HTTP_{exc.status_code}"
    error.http_status = exc.status_code
    return error_response(error)


async def handle_unexpected(_request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Beklenmeyen hata", exc_info=exc)
    return error_response(AppError(detail=type(exc).__name__))


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, handle_app_error)
    app.add_exception_handler(RequestValidationError, handle_validation_error)
    app.add_exception_handler(StarletteHTTPException, handle_http_error)
    app.add_exception_handler(Exception, handle_unexpected)
