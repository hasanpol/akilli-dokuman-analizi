"""FastAPI bağımlılıkları: rotalar servislere buradan ulaşır.

`Services` uygulama açılırken bir kez kurulur ve `app.state.services`'te durur
(bkz. app/main.py). Rota fonksiyonu `services: ServicesDep` parametresi yazınca FastAPI
onu otomatik verir.
"""

from typing import Annotated, cast

from fastapi import Depends, Request

from app.services.container import Services


def get_services(request: Request) -> Services:
    return cast(Services, request.app.state.services)


ServicesDep = Annotated[Services, Depends(get_services)]


def require_documents(services: Services, document_ids: list[str]) -> None:
    """Kapsamdaki her doküman kütüphanede (hazır) olmalı; yoksa 404 DOCUMENT_NOT_FOUND."""
    for document_id in document_ids:
        services.ingestion.get(document_id)
