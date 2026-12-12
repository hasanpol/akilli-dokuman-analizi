"""Model uçları: 3 modelin durumu ve etkinleştirme."""

from fastapi import APIRouter

from app.api.deps import ServicesDep
from app.api.schemas.common import ERROR_RESPONSES
from app.api.schemas.models import ModelStatusOut

router = APIRouter(prefix="/models", tags=["modeller"], responses=ERROR_RESPONSES)


@router.get("", response_model=list[ModelStatusOut])
def list_models(services: ServicesDep) -> list[ModelStatusOut]:
    """Ministral 3B, Ministral 8B, BİLGE 9B: kullanılabilir mi, şu an GPU'da mı."""
    return [ModelStatusOut.of(s) for s in services.models.statuses()]


@router.post("/{model_id}/activate", response_model=ModelStatusOut)
def activate_model(model_id: str, services: ServicesDep) -> ModelStatusOut:
    """Modeli önceden yükler (VRAM politikasıyla). BİLGE için ~6 sn sürer; bu sırada
    GET /api/models BİLGE'yi `loading` gösterir. İlk soru beklemesin diye kullanılır."""
    services.models.ensure_ready(model_id)
    services.models.touch()
    return next(ModelStatusOut.of(s) for s in services.models.statuses() if s.id == model_id)
