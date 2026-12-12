"""İstek günlüğü (F4.1): her istek için "GET /api/documents -> 200 (12 ms)".

Saf ASGI ara katmanı olarak yazıldı (Starlette'in BaseHTTPMiddleware'i değil): akış
(SSE) yanıtlarını tamponlamaz ve istemci bağlantıyı kesince iptal olduğu gibi iletilir.
Süre, yanıtın son baytı gönderilince ölçülür; SSE'de bu akışın bitişidir.
"""

import logging
import time
from typing import Any

from starlette.types import ASGIApp, Message, Receive, Scope, Send

logger = logging.getLogger("app.api.requests")


class RequestLogMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        started = time.perf_counter()
        status: dict[str, Any] = {"code": 500}

        async def send_and_remember(message: Message) -> None:
            if message["type"] == "http.response.start":
                status["code"] = message["status"]
            await send(message)

        try:
            await self.app(scope, receive, send_and_remember)
        finally:
            elapsed = (time.perf_counter() - started) * 1000
            logger.info(
                "%s %s -> %s (%.0f ms)", scope["method"], scope["path"], status["code"], elapsed
            )
