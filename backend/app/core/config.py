from functools import lru_cache
from pathlib import Path
from typing import Annotated

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=("../.env", ".env"),
        env_prefix="APP_",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
    )

    env: str = "development"
    log_level: str = "INFO"
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"]
    )

    database_url: str = Field(
        default="postgresql+asyncpg://doc2do:doc2do_dev_password@localhost:5432/doc2do",
        validation_alias="DATABASE_URL",
    )
    storage_path: Path = Field(default=Path("data"), validation_alias="DOC2DO_STORAGE_PATH")
    upload_path: Path = Field(default=Path("uploads"), validation_alias="DOC2DO_UPLOAD_PATH")
    max_upload_mb: int = Field(default=25, validation_alias="DOC2DO_MAX_UPLOAD_MB")

    llm_provider: str = Field(default="openai_compatible", validation_alias="LLM_PROVIDER")
    llm_base_url: str = Field(default="https://api.openai.com/v1", validation_alias="LLM_BASE_URL")
    llm_api_key: SecretStr | None = Field(default=None, validation_alias="LLM_API_KEY")
    llm_model: str | None = Field(default=None, validation_alias="LLM_MODEL")
    llm_timeout_seconds: int = Field(default=60, gt=0, validation_alias="LLM_TIMEOUT_SECONDS")

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
