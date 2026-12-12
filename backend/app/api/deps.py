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
