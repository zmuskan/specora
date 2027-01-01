"""Environment-based settings. DATABASE_URL must be set in production."""

from __future__ import annotations

from functools import lru_cache
from typing import Annotated, Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: Literal["development", "test", "production"] = "development"
    log_level: str = "INFO"
    database_url: str = "postgresql+psycopg://specora:specora@localhost:5432/specora"
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:3000"]
    )

    # Embeddings. "none" switches dense retrieval off; lexical search keeps working.
    embedding_provider: Literal["onnx", "none"] = "onnx"
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    embedding_revision: str = "5c38ec7c405ec4b44b94cc5a9bb96e735b38267a"
    model_cache_dir: str = "../models"

    # Reranking. "cross_encoder" is optional and was benchmarked against "features".
    reranker: Literal["features", "cross_encoder"] = "features"
    cross_encoder_model: str = "cross-encoder/ms-marco-MiniLM-L6-v2"
    cross_encoder_revision: str = "233902d25c440f23af6f7d6e94d2946bac0bee0a"

    # Optional language model, any server with an OpenAI-compatible chat endpoint.
    generation_provider: Literal["none", "openai_compatible"] = "none"
    generation_base_url: str = ""
    generation_model: str = ""
    generation_api_key: SecretStr = SecretStr("")
    generation_timeout_seconds: float = 12.0

    rate_limit_per_minute: int = 60
    record_search_events: bool = True
    session_cookie_secure: bool = False

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [part.strip() for part in value.split(",") if part.strip()]
        return value

    @field_validator("database_url")
    @classmethod
    def _use_psycopg(cls, value: str) -> str:
        for prefix in ("postgres://", "postgresql://"):
            if value.startswith(prefix):
                return "postgresql+psycopg://" + value.removeprefix(prefix)
        return value

    @model_validator(mode="after")
    def _check(self) -> Settings:
        if self.generation_provider != "none" and not (
            self.generation_base_url and self.generation_model
        ):
            raise ValueError("GENERATION_BASE_URL and GENERATION_MODEL are required.")
        if self.app_env == "production":
            if "*" in self.cors_origins:
                raise ValueError("CORS_ORIGINS must list exact origins in production.")
            if "database_url" not in self.model_fields_set:
                raise ValueError("DATABASE_URL is required in production.")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
