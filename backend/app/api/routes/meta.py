from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class CapabilityState(BaseModel):
    phase: str
    available: bool
    detail: str


class MetaResponse(BaseModel):
    name: str
    tagline: str
    version: str
    capabilities: list[CapabilityState]


@router.get("/meta", response_model=MetaResponse)
async def application_metadata() -> MetaResponse:
    return MetaResponse(
        name="Doc2Do",
        tagline="From Docs to Done.",
        version="0.1.0",
        capabilities=[
            CapabilityState(
                phase="Phase 0",
                available=True,
                detail="Application foundation and data contracts",
            ),
            CapabilityState(
                phase="Phase 1",
                available=True,
                detail="Markdown evidence, model preview, workflow review, and manual checklists",
            ),
        ],
    )
