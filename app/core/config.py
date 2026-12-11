"""Application settings loaded dynamically via pydantic-settings."""

import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

_INSECURE_SECRET_MARKERS = (
    "replace-with",
    "change_me",
    "changeme",
    "secret",
    "default",
)

_ENV_FILE_MAP = {
    "development": ".env.dev",
    "testing": ".env.test",
    "production": ".env.prod",
}


def resolve_env_file() -> str | None:
    """Resolve the active env file while letting real OS env vars take precedence."""
    explicit_env_file = os.getenv("ENV_FILE")
    if explicit_env_file:
        return explicit_env_file

    environment = os.getenv("ENVIRONMENT", "").strip().lower()
    mapped_file = _ENV_FILE_MAP.get(environment)
    if mapped_file and Path(mapped_file).is_file():
        return mapped_file

    if Path(".env").is_file():
        return ".env"
    if Path(".env.dev").is_file():
        return ".env.dev"
    return None


class Settings(BaseSettings):
    """Validated, environment-aware configuration for the BWP backend API."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    APP_NAME: str = "Buddhist Welfare Program API"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: Literal["development", "testing", "production"] = "development"
    DATABASE_URL: str = Field(..., min_length=1, repr=False)
    SECRET_KEY: SecretStr = Field(..., min_length=16)
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30, ge=1, le=1440)
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=30, ge=1, le=365)
    PAYMENT_WEBHOOK_SECRET: SecretStr = Field(..., min_length=16)
    ALLOWED_ORIGINS: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:3000"]
    )
    MOCK_MODE: bool = False
    # TODO-remove: dev-only auth stub flag for local M3/M4 testing before Person A's auth merges
    DEV_AUTH_STUB_ENABLED: bool = False

    @field_validator("ALLOWED_ORIGINS", mode="before")
    @classmethod
    def parse_allowed_origins(cls, value: Any) -> list[str]:
        """Parse comma-separated origins or JSON arrays and reject wildcards."""
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return []
            if stripped.startswith("["):
                parsed = json.loads(stripped)
                if not isinstance(parsed, list):
                    raise ValueError("ALLOWED_ORIGINS JSON must be a list of strings")
                origins = [str(item).strip() for item in parsed if str(item).strip()]
            else:
                origins = [item.strip() for item in stripped.split(",") if item.strip()]
        elif isinstance(value, list):
            origins = [str(item).strip() for item in value if str(item).strip()]
        else:
            raise ValueError("ALLOWED_ORIGINS must be a comma-separated string or list")

        if "*" in origins:
            raise ValueError("Wildcard '*' is not allowed in ALLOWED_ORIGINS")
        return origins

    @model_validator(mode="after")
    def validate_production_safety(self) -> "Settings":
        """Fail safely if production secrets are missing, weak, or mocked."""
        if self.ENVIRONMENT == "production":
            if self.MOCK_MODE:
                raise ValueError("MOCK_MODE cannot be enabled in production")
            if self.DEV_AUTH_STUB_ENABLED:
                raise ValueError("DEV_AUTH_STUB_ENABLED cannot be enabled in production")

            for field_name, secret in (
                ("SECRET_KEY", self.SECRET_KEY.get_secret_value()),
                ("PAYMENT_WEBHOOK_SECRET", self.PAYMENT_WEBHOOK_SECRET.get_secret_value()),
            ):
                lowered = secret.lower()
                if len(secret) < 32 or any(
                    lowered.startswith(marker) for marker in _INSECURE_SECRET_MARKERS
                ):
                    raise ValueError(
                        f"{field_name} must be a strong, non-placeholder secret (>=32 chars) "
                        "in production"
                    )

            if not self.ALLOWED_ORIGINS:
                raise ValueError("ALLOWED_ORIGINS must be explicitly configured in production")

        return self


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance using the resolved env file."""
    env_file = resolve_env_file()
    if env_file:
        return Settings(_env_file=env_file)
    return Settings()


settings = get_settings()
