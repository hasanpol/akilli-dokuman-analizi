"""Üretim modu (F9.1): derlenmiş frontend'i API ile aynı porttan sunar.

`npm run build` → `frontend/dist/` klasörü oluşur:
  dist/index.html          tek sayfa uygulamanın giriş dosyası
  dist/assets/*.js, *.css  adında içerik özeti (hash) olan paket dosyaları

Bu modül varsa üç kural uygular:
  1) `/assets/...` → dosya olduğu gibi gönderilir. Adı içerikle değiştiği için tarayıcı
     uzun süre önbellekte tutabilir.
  2) dist kökündeki başka bir dosya (ör. `/favicon.svg`) → o dosya; tarayıcı her seferinde
     değişip değişmediğini sorar.
  3) Geri kalan her GET adresi (ör. `/sohbet/12`, `/dokumanlar`) → `index.html`.
     Sayfa yönlendirmesini tarayıcıdaki React Router yapar; sunucu yalnız giriş dosyasını
     verir. Böylece derin bağlantı ya da F5 (yenile) 404 vermez.

`/api/...` adresleri bu kurala girmez: bilinmeyen bir API adresi yine Türkçe JSON 404 döner.
dist yoksa (geliştirme modu: Vite 5173'te çalışır) hiçbir şey eklenmez.
Node.js yalnız derleme için gerekir; uygulamayı çalıştırmak için gerekmez (PLAN K-05).
"""

import logging
import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import Response
from starlette.staticfiles import PathLike
from starlette.types import Scope

logger = logging.getLogger(__name__)

# Sunucunun kendine ayırdığı yollar: bunlar asla index.html'e düşmez.
RESERVED_PREFIXES = ("api/", "docs", "redoc", "openapi.json")

# index.html her açılışta yeniden istenmeli; yoksa yeni derlemeden sonra tarayıcı
# eski paket adlarını arar. Kökteki logolar da adları değişmeden yenilenebildiği için
# her seferinde sorulur (değişmediyse 304). Paket dosyaları ise adları değişmedikçe aynıdır.
NO_CACHE = {"Cache-Control": "no-cache"}
LONG_CACHE = "public, max-age=31536000, immutable"


class _AssetFiles(StaticFiles):
    """Paket dosyalarına uzun önbellek başlığı ekleyen StaticFiles."""

    def file_response(
        self,
        full_path: PathLike,
        stat_result: os.stat_result,
        scope: Scope,
        status_code: int = 200,
    ) -> Response:
        response = super().file_response(full_path, stat_result, scope, status_code)
        response.headers["Cache-Control"] = LONG_CACHE
        return response


def _is_reserved(path: str) -> bool:
    return path == "api" or path.startswith(RESERVED_PREFIXES)


def install_frontend(app: FastAPI, dist: Path | None) -> bool:
    """dist geçerliyse statik sunumu ve tek sayfa yedeğini kurar. Kurulduysa True döner.

    En sona çağrılmalıdır: yakalayıcı rota (`/{path}`), kendinden önce eklenen API
    rotalarını gölgelemez ama sonradan eklenenleri gölgeler.
    """
    if dist is None or not (dist / "index.html").is_file():
        logger.info("Derlenmiş frontend yok (%s); yalnız API sunuluyor.", dist)
        return False

    root = dist.resolve()
    index = root / "index.html"
    assets = root / "assets"
    if assets.is_dir():
        app.mount("/assets", _AssetFiles(directory=assets), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_frontend(full_path: str) -> FileResponse:
        if _is_reserved(full_path):
            raise StarletteHTTPException(status_code=404)
        if full_path:
            candidate = (root / full_path).resolve()
            # `..` ile dist dışına çıkmaya çalışan adresler dosya olarak sunulmaz.
            if candidate.is_relative_to(root) and candidate.is_file():
                return FileResponse(candidate, headers=NO_CACHE)
            # Uzantılı ama olmayan dosya (ör. eski paket adı) gerçekten 404'tür;
            # index.html dönmek tarayıcıda anlaşılmaz bir "JS değil HTML geldi" hatası verir.
            if Path(full_path).suffix:
                raise StarletteHTTPException(status_code=404)
        return FileResponse(index, headers=NO_CACHE)

    logger.info("Frontend sunuluyor: %s", root)
    return True
