"""Bütün rotalar /api önekiyle tek router'da toplanır."""

from fastapi import APIRouter

from app.api.routes import conversations, documents, health, models, search

api_router = APIRouter(prefix="/api")
for module in (health, models, documents, search, conversations):
    api_router.include_router(module.router)
