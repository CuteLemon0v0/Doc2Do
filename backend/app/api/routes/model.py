from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.ai.provider import OpenAICompatibleProvider, ProviderError
from app.api.errors import ApiError
from app.core.config import Settings, get_settings

router = APIRouter(prefix="/model")
ModelSettings = Annotated[Settings, Depends(get_settings)]


class ModelConnection(BaseModel):
    configured: bool
    endpoint: str | None = None
    model: str | None = None
    message: str | None = None


class TestResponse(BaseModel):
    status: Literal["ok"]


def require_provider(settings: Settings) -> OpenAICompatibleProvider:
    try:
        return OpenAICompatibleProvider(settings)
    except ProviderError as exc:
        raise ApiError(409, exc.code, str(exc)) from exc


@router.get("", response_model=ModelConnection)
async def read_model(settings: ModelSettings) -> ModelConnection:
    try:
        provider = OpenAICompatibleProvider(settings)
    except ProviderError as exc:
        return ModelConnection(configured=False, message=str(exc))
    return ModelConnection(configured=True, endpoint=provider.endpoint, model=provider.model)


@router.post("/test", response_model=TestResponse)
async def test_connection(settings: ModelSettings) -> TestResponse:
    provider = require_provider(settings)
    try:
        return await provider.generate_structured(
            system_prompt='Return the JSON object {"status":"ok"}.',
            user_prompt="Doc2Do connection test.",
            output_model=TestResponse,
        )
    except ProviderError as exc:
        raise ApiError(502, exc.code, str(exc)) from exc
