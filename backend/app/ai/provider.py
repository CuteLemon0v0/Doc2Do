import asyncio
import json
from typing import Protocol, TypeVar

import httpx
from pydantic import BaseModel

from app.core.config import Settings

StructuredOutput = TypeVar("StructuredOutput", bound=BaseModel)


class LLMProvider(Protocol):
    async def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        output_model: type[StructuredOutput],
    ) -> StructuredOutput:
        """Return validated structured output or raise a provider-specific error."""
        ...


class ProviderError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class OpenAICompatibleProvider:
    def __init__(self, settings: Settings) -> None:
        try:
            base_url = httpx.URL(settings.llm_base_url)
        except (httpx.InvalidURL, ValueError):
            base_url = httpx.URL("")
        model = (settings.llm_model or "").strip()
        if (
            settings.llm_provider != "openai_compatible"
            or not model
            or base_url.scheme not in {"http", "https"}
            or not base_url.host
            or base_url.userinfo
            or base_url.query
            or base_url.fragment
        ):
            raise ProviderError(
                "model_not_configured",
                "Set LLM_MODEL and a valid HTTP(S) LLM_BASE_URL in .env, then restart the API.",
            )
        self.endpoint = str(
            base_url.copy_with(path=f"{base_url.path.rstrip('/')}/chat/completions")
        )
        self.model = model
        self.api_key = settings.llm_api_key
        self.timeout = settings.llm_timeout_seconds

    def payload(self, system_prompt: str, user_prompt: str) -> dict[str, object]:
        return {
            "model": self.model,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }

    async def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        output_model: type[StructuredOutput],
    ) -> StructuredOutput:
        headers = {}
        if self.api_key and self.api_key.get_secret_value():
            headers["Authorization"] = f"Bearer {self.api_key.get_secret_value()}"
        try:
            async with (
                asyncio.timeout(self.timeout),
                httpx.AsyncClient(timeout=self.timeout, trust_env=False) as client,
                client.stream(
                    "POST",
                    self.endpoint,
                    headers=headers,
                    json=self.payload(system_prompt, user_prompt),
                ) as response,
            ):
                if 300 <= response.status_code < 400:
                    raise ProviderError("model_redirect", "The model endpoint returned a redirect.")
                response.raise_for_status()
                body = bytearray()
                async for chunk in response.aiter_bytes():
                    body.extend(chunk)
                    if len(body) > 512 * 1024:
                        raise ProviderError(
                            "model_response_too_large", "The model response is too large."
                        )
        except (httpx.TimeoutException, TimeoutError) as exc:
            raise ProviderError("model_timeout", "The model endpoint timed out.") from exc
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            raise ProviderError(
                "model_http_error", f"The model endpoint returned HTTP {status}."
            ) from exc
        except (httpx.RequestError, UnicodeError) as exc:
            raise ProviderError(
                "model_unreachable", "Could not contact the model endpoint."
            ) from exc

        try:
            choice = json.loads(body)["choices"][0]
            if choice.get("finish_reason") in {"length", "content_filter", "tool_calls"}:
                raise ValueError("Incomplete response")
            return output_model.model_validate_json(choice["message"]["content"], strict=True)
        except (AttributeError, KeyError, IndexError, TypeError, ValueError) as exc:
            raise ProviderError(
                "model_invalid_output", "The model returned incomplete or invalid structured JSON."
            ) from exc
