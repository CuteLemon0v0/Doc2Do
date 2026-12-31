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
                httpx.AsyncClient(
                    timeout=self.timeout,
                    trust_env=False,
                    # HTTPX retries connection establishment only, before sending the POST.
                    transport=httpx.AsyncHTTPTransport(retries=1, trust_env=False),
                ) as client,
            ):
                body = await self.read_response(
                    client, headers, self.payload(system_prompt, user_prompt)
                )
        except (httpx.TimeoutException, TimeoutError) as exc:
            raise ProviderError("model_timeout", "The model endpoint timed out.") from exc
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            raise ProviderError(
                "model_http_error", f"The model endpoint returned HTTP {status}."
            ) from exc
        except httpx.DecodingError as exc:
            raise ProviderError(
                "model_invalid_output", "The model response could not be decoded."
            ) from exc
        except (httpx.RequestError, UnicodeError, ValueError) as exc:
            raise ProviderError(
                "model_unreachable", "Could not contact the model endpoint."
            ) from exc

        try:
            choice = json.loads(body)["choices"][0]
            if choice.get("finish_reason") in ("length", "content_filter", "tool_calls"):
                raise ValueError("Incomplete response")
            return output_model.model_validate_json(choice["message"]["content"], strict=True)
        except (AttributeError, KeyError, IndexError, TypeError, ValueError) as exc:
            raise ProviderError(
                "model_invalid_output", "The model returned incomplete or invalid structured JSON."
            ) from exc

    async def read_response(
        self, client: httpx.AsyncClient, headers: dict[str, str], payload: dict[str, object]
    ) -> bytearray:
        async with client.stream("POST", self.endpoint, headers=headers, json=payload) as response:
            if 300 <= response.status_code < 400:
                raise ProviderError("model_redirect", "The model endpoint returned a redirect.")
            status = response.status_code
            if status in (401, 403):
                raise ProviderError(
                    "model_auth_failed",
                    "The model refused access. Check LLM_API_KEY and model access.",
                )
            if status == 429 or status >= 500:
                raise ProviderError(
                    "model_temporarily_unavailable",
                    f"The model returned HTTP {status}. Review a new preview after waiting.",
                )
            response.raise_for_status()
            body = bytearray()
            async for chunk in response.aiter_bytes():
                if len(body) + len(chunk) > 512 * 1024:
                    raise ProviderError(
                        "model_response_too_large", "The model response is too large."
                    )
                body.extend(chunk)
            return body
