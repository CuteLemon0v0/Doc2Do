from fastapi import APIRouter

from app.api.routes import documents, health, meta, workspaces

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(meta.router, tags=["meta"])
api_router.include_router(workspaces.router, tags=["workspaces"])
api_router.include_router(documents.router, tags=["documents"])
