from fastapi import APIRouter

from app.api.v1 import assistant, datasets, health, metrics

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(datasets.router)
api_router.include_router(metrics.router)
api_router.include_router(assistant.router)
