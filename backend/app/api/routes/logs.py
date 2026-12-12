"""GET /api/logs/export.csv: sorgu kaydı (Excel'de açılır)."""

from datetime import datetime

from fastapi import APIRouter, Response

from app.api.deps import ServicesDep
from app.api.schemas.common import ERROR_RESPONSES
from app.services.query_log import to_csv

router = APIRouter(prefix="/logs", tags=["kayıtlar"], responses=ERROR_RESPONSES)


@router.get(
    "/export.csv",
    response_class=Response,
    responses={200: {"content": {"text/csv": {}}, "description": "Sorgu kaydı (CSV)"}},
)
def export_query_log(services: ServicesDep) -> Response:
    """Her soru bir satır: soru, arama, model, istem sürümü, cevap, süreler, token'lar, bağlam.
    Ayraç `;`, UTF-8 BOM, ondalık virgül (Türkçe Excel)."""
    data = to_csv(services.conversations.query_log_rows())
    name = f"sorgu_kaydi_{datetime.now():%Y%m%d_%H%M}.csv"
    return Response(
        data,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{name}"'},
    )
