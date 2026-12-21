"""Application settings loaded dynamically via pydantic-settings."""

import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

from app.core.database_url import build_database_url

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
    """Resolve the active env file while allowing OS environment variables."""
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

    # Application configuration
    APP_NAME: str = "Buddhist Welfare Program API"
    APP_VERSION: str = "0.1.0"

    ENVIRONMENT: Literal["development", "testing", "production"] = "development"

    # Database configuration
    DATABASE_URL: str = Field(..., min_length=1, repr=False)
    SOURCE_DATABASE_URL: SecretStr | None = Field(default=None, repr=False)

    # Authentication and security
    SECRET_KEY: SecretStr = Field(..., min_length=16)

    JWT_ALGORITHM: str = "HS256"

    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30, ge=1, le=1440)

    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=30, ge=1, le=365)

    # Optional payment configuration.
    # Payment webhooks must remain disabled unless configured.
    PAYMENT_WEBHOOK_SECRET: SecretStr | None = Field(default=None, min_length=16)

    # Frontend CORS configuration
    ALLOWED_ORIGINS: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:3000"]
    )

    # Optional Supabase KYC storage. Secure uploads fail closed unless configured.
    SUPABASE_URL: str | None = None
    SUPABASE_SECRET_KEY: SecretStr | None = Field(default=None, repr=False)
    KYC_ENCRYPTION_KEY: SecretStr | None = Field(default=None, repr=False)
    KYC_MAX_FILE_SIZE_BYTES: int = Field(default=10 * 1024 * 1024, ge=1, le=50 * 1024 * 1024)

    # Development and testing configuration
    MOCK_MODE: bool = False

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def normalize_database_url(cls, value: Any) -> Any:
        """Use psycopg v3 for PostgreSQL URLs supplied without a SQLAlchemy driver."""
        if not isinstance(value, str):
            return value

        if value.startswith(("postgres://", "postgresql://", "postgresql+psycopg://")):
            return build_database_url(value).render_as_string(hide_password=False)

        return value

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
        """Validate production secrets and application safety."""

        if self.ENVIRONMENT == "production":
            if self.MOCK_MODE:
                raise ValueError("MOCK_MODE cannot be enabled in production")

            # Validate the main application secret.
            secret = self.SECRET_KEY.get_secret_value()
            lowered_secret = secret.lower()

            if len(secret) < 32 or any(
                lowered_secret.startswith(marker) for marker in _INSECURE_SECRET_MARKERS
            ):
                raise ValueError(
                    "SECRET_KEY must be a strong, non-placeholder "
                    "secret of at least 32 characters in production"
                )

            # Payment secret is optional when payments are not enabled.
            # If provided, it must be strong.
            if self.PAYMENT_WEBHOOK_SECRET is not None:
                payment_secret = self.PAYMENT_WEBHOOK_SECRET.get_secret_value()

                lowered_payment_secret = payment_secret.lower()

                if len(payment_secret) < 32 or any(
                    lowered_payment_secret.startswith(marker) for marker in _INSECURE_SECRET_MARKERS
                ):
                    raise ValueError(
                        "PAYMENT_WEBHOOK_SECRET must be a strong, "
                        "non-placeholder secret of at least 32 "
                        "characters in production"
                    )

            if not self.ALLOWED_ORIGINS:
                raise ValueError("ALLOWED_ORIGINS must be explicitly configured in production")

        return self


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings using the resolved env file."""

    env_file = resolve_env_file()

    if env_file:
        return Settings(_env_file=env_file)

    return Settings()


settings = get_settings()
