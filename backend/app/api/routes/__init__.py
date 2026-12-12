"""Bütün rotalar /api önekiyle tek router'da toplanır."""

from fastapi import APIRouter

from app.api.routes import conversations, documents, health, jobs, logs, models, search

api_router = APIRouter(prefix="/api")
for module in (health, models, documents, jobs, search, conversations, logs):
    api_router.include_router(module.router)
