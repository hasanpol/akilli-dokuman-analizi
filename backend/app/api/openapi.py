"""OpenAPI belgesine SSE olay şemalarını ekler (F4.2).

FastAPI akış (SSE) yanıtlarının içeriğini bilemez. Olay modelleri burada belgeye eklenir;
böylece frontend tipleri (F5.7, openapi-typescript) olayları da kapsar.
"""

from collections.abc import Sequence
from typing import Any

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi
from pydantic import BaseModel
from pydantic.json_schema import models_json_schema


def install_openapi(app: FastAPI, extra_models: Sequence[type[BaseModel]]) -> None:
    def build() -> dict[str, Any]:
        if app.openapi_schema:
            return app.openapi_schema
        schema = get_openapi(
            title=app.title,
            version=app.version,
            description=app.description,
            routes=app.routes,
            tags=app.openapi_tags,
        )
        _, extra = models_json_schema(
            [(model, "serialization") for model in extra_models],
            ref_template="#/components/schemas/{model}",
        )
        schema.setdefault("components", {}).setdefault("schemas", {}).update(extra.get("$defs", {}))
        app.openapi_schema = schema
        return schema

    app.openapi = build  # type: ignore[method-assign]
