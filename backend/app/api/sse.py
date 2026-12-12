"""SSE (Server-Sent Events) yardımcıları (F4.2).

SSE, sunucudan tarayıcıya tek yönlü bir metin akışıdır. Her olay boş satırla biter:

    event: token
    data: {"type": "token", "text": "Risk, "}

Servislerimiz (ör. `ChatService.ask`) senkron üreteçtir (generator) ve model cevabını
beklerken iş parçacığını bloklar. Sunucunun olay döngüsü (asyncio) bloklanmasın diye üreteç
ayrı bir iş parçacığında çalışır; olaylar bir kuyruk üzerinden akışa aktarılır.

İstemci bağlantıyı keserse (sekme kapandı, "Durdur") akış kapanır ve `cancel` olayı kurulur.
Sağlayıcı bir sonraki token'da durur, ChatService yarım cevabı "stopped" olarak kaydeder.
Starlette kopmayı iki yoldan bildirir: akış görevini iptal ederek ya da `send` sırasında hata
vererek. `EventStreamResponse` ikinci durumda da akışı açıkça kapatır, böylece iki yolda da
`cancel` kurulur.
"""

import asyncio
import threading
from collections.abc import AsyncIterator, Callable, Iterator
from contextlib import suppress
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel
from starlette.responses import StreamingResponse
from starlette.types import Receive, Scope, Send

KEEPALIVE = ": keep-alive\n\n"  # ":" ile başlayan satır yorumdur; tarayıcı yok sayar


def format_event(data: BaseModel) -> str:
    """Bir olay modelini SSE metnine çevirir. Olay adı modelin `type` alanıdır."""
    event = getattr(data, "type", "message")
    return f"event: {event}\ndata: {data.model_dump_json()}\n\n"


class EventStreamResponse(StreamingResponse):
    media_type = "text/event-stream"

    def __init__(self, content: AsyncIterator[str], status_code: int = 200) -> None:
        # status_code imzada durmalı: FastAPI OpenAPI belgesindeki durum kodunu buradan okur.
        super().__init__(
            content,
            status_code=status_code,
            # Ara katmanlar (vekil sunucu, tarayıcı) akışı tamponlamasın ya da saklamasın.
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        try:
            await super().__call__(scope, receive, send)
        finally:
            close = getattr(self.body_iterator, "aclose", None)
            if close is not None:
                await close()


@dataclass(frozen=True)
class _Failure:
    error: BaseException


_END = object()


async def stream_from_thread[T](
    produce: Callable[[threading.Event], Iterator[T]], keepalive: float = 15.0
) -> AsyncIterator[T | None]:
    """`produce(cancel)` üretecini ayrı iş parçacığında çalıştırıp olaylarını sırayla verir.

    `keepalive` saniye boyunca olay gelmezse `None` verir (çağıran bunu bağlantıyı canlı tutan
    yorum satırına çevirir; ör. 8B modeli ilk kez yüklenirken). Akış herhangi bir sebeple
    kapanırsa (bitti, istemci koptu, hata) `cancel` kurulur.
    """
    cancel = threading.Event()
    loop = asyncio.get_running_loop()
    queue: asyncio.Queue[Any] = asyncio.Queue()

    def put(item: object) -> None:
        # Olay döngüsü kapandıysa (sunucu duruyor) olay atılır.
        with suppress(RuntimeError):
            loop.call_soon_threadsafe(queue.put_nowait, item)

    def work() -> None:
        try:
            for item in produce(cancel):
                put(item)
        except BaseException as exc:  # noqa: BLE001 — akışa taşınır
            put(_Failure(exc))
        finally:
            put(_END)

    threading.Thread(target=work, name="sse-producer", daemon=True).start()
    try:
        while True:
            try:
                item = await asyncio.wait_for(queue.get(), timeout=keepalive)
            except TimeoutError:
                yield None
                continue
            if item is _END:
                return
            if isinstance(item, _Failure):
                raise item.error
            yield item
    finally:
        cancel.set()
