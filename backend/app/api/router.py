from fastapi import APIRouter

from app.api.routes import documents, generation, health, meta, model, workflows, workspaces

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(meta.router, tags=["meta"])
api_router.include_router(workspaces.router, tags=["workspaces"])
api_router.include_router(documents.router, tags=["documents"])
api_router.include_router(model.router, tags=["model"])
api_router.include_router(generation.router, tags=["generation"])
api_router.include_router(workflows.router, tags=["workflows"])
