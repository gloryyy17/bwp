"""M0 verification tests for health checks, mock mode, config safety, and error handling."""

import os
from unittest.mock import MagicMock

import pytest

os.environ["ENVIRONMENT"] = "testing"
os.environ["DATABASE_URL"] = (
    "postgresql+psycopg://bwp_user:super_secret_db_pass@localhost:5432/bwp_test_db"
)
os.environ["SECRET_KEY"] = "test-only-jwt-secret-key-at-least-32-chars"
os.environ["PAYMENT_WEBHOOK_SECRET"] = "test-only-webhook-secret-at-least-32-chars"
os.environ["ALLOWED_ORIGINS"] = "http://localhost:3000"
os.environ["MOCK_MODE"] = "true"

from fastapi.testclient import TestClient  # noqa: E402
from pydantic import ValidationError  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402
from sqlalchemy.exc import OperationalError  # noqa: E402

from app.core.config import Settings, get_settings  # noqa: E402
from app.core.database import get_db  # noqa: E402
from app.main import app  # noqa: E402


def test_health_check_success() -> None:
    """GET /health returns 200 when the database executes SELECT 1."""
    mock_session = MagicMock()

    def override_get_db():
        yield mock_session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            response = client.get("/health")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}
    assert "X-Request-ID" in response.headers
    mock_session.execute.assert_called_once()


def test_health_check_db_unavailable_hides_credentials() -> None:
    """GET /health returns 503 without leaking DB credentials or internal errors."""
    mock_session = MagicMock()
    mock_session.execute.side_effect = OperationalError(
        "SELECT 1",
        {},
        Exception("password authentication failed for user bwp_user super_secret_db_pass"),
    )

    def override_get_db():
        yield mock_session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            response = client.get("/health")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 503
    assert response.json() == {
        "error": {
            "code": "HTTP_503",
            "message": "Database connectivity check failed",
        }
    }
    raw_body = response.text
    assert "super_secret_db_pass" not in raw_body
    assert "bwp_user" not in raw_body
    assert "OperationalError" not in raw_body
    assert "test-only-jwt-secret" not in raw_body


def test_unknown_route_returns_standardized_error() -> None:
    """Unknown routes return consistent JSON error shape."""
    with TestClient(app) as client:
        response = client.get("/api/v1/nonexistent")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "HTTP_404"


def test_mock_mode_endpoints_and_disable_guard() -> None:
    """Mock endpoints return labeled contract payloads in MOCK_MODE and 403 when disabled."""
    with TestClient(app) as client:
        status_resp = client.get("/api/v1/mock/status")
        causes_resp = client.get("/api/v1/mock/causes")
        kyc_resp = client.get("/api/v1/mock/kyc/status")
        preview_resp = client.post(
            "/api/v1/mock/donations/preview",
            json={
                "cause_id": "00000000-0000-4000-8000-000000000101",
                "amount_paise": 50000,
                "currency": "inr",
            },
        )

    assert status_resp.status_code == 200
    assert status_resp.json()["mock"] is True
    assert causes_resp.status_code == 200
    assert len(causes_resp.json()["items"]) >= 1
    assert kyc_resp.status_code == 200
    assert kyc_resp.json()["mock"] is True
    assert preview_resp.status_code == 200
    preview_data = preview_resp.json()
    assert preview_data["mock"] is True
    assert preview_data["amount_paise"] == 50000
    assert preview_data["currency"] == "INR"
    assert preview_data["creates_verified_payment"] is False
    assert preview_data["creates_ledger_entry"] is False

    disabled_settings = Settings(
        ENVIRONMENT="development",
        DATABASE_URL="postgresql+psycopg://u:p@localhost:5432/db",
        SECRET_KEY="a" * 32,
        PAYMENT_WEBHOOK_SECRET="b" * 32,
        ALLOWED_ORIGINS="http://localhost:3000",
        MOCK_MODE=False,
    )
    app.dependency_overrides[get_settings] = lambda: disabled_settings
    try:
        with TestClient(app) as client:
            blocked_resp = client.get("/api/v1/mock/status")
    finally:
        app.dependency_overrides.clear()

    assert blocked_resp.status_code == 403


def test_production_settings_rejects_placeholder_or_mock_mode() -> None:
    """Production configuration fails safely on placeholder secrets or MOCK_MODE=true."""
    with pytest.raises(ValidationError):
        Settings(
            ENVIRONMENT="production",
            DATABASE_URL="postgresql+psycopg://u:p@localhost:5432/prod",
            SECRET_KEY="replace-with-a-64-char-cryptographically-random-secret",
            PAYMENT_WEBHOOK_SECRET="b" * 32,
            ALLOWED_ORIGINS="https://app.bwp.example.org",
            MOCK_MODE=False,
        )

    with pytest.raises(ValidationError):
        Settings(
            ENVIRONMENT="production",
            DATABASE_URL="postgresql+psycopg://u:p@localhost:5432/prod",
            SECRET_KEY="a" * 40,
            PAYMENT_WEBHOOK_SECRET="b" * 40,
            ALLOWED_ORIGINS="https://app.bwp.example.org",
            MOCK_MODE=True,
        )


def test_payment_webhook_secret_is_optional_when_payments_are_disabled() -> None:
    """Webhook secret may be omitted in production while payment integration is disabled."""
    settings = Settings(
        ENVIRONMENT="production",
        DATABASE_URL="postgresql+psycopg://u:p@localhost:5432/db",
        SECRET_KEY="a" * 40,
        PAYMENT_WEBHOOK_SECRET=None,
        ALLOWED_ORIGINS="https://admin.bwp.example.org",
        MOCK_MODE=False,
    )

    assert settings.PAYMENT_WEBHOOK_SECRET is None


@pytest.mark.parametrize(
    ("database_url", "expected_url"),
    [
        (
            "postgresql://user:pass@db.example.org:5432/bwp",
            "postgresql+psycopg://user:pass@db.example.org:5432/bwp",
        ),
        (
            "postgres://user:pass@db.example.org:5432/bwp",
            "postgresql+psycopg://user:pass@db.example.org:5432/bwp",
        ),
        (
            "postgresql+psycopg://user:pass@db.example.org:5432/bwp",
            "postgresql+psycopg://user:pass@db.example.org:5432/bwp",
        ),
    ],
)
def test_database_url_uses_psycopg_v3(database_url: str, expected_url: str) -> None:
    """Normalize provider PostgreSQL URLs while preserving explicit psycopg v3 URLs."""
    settings = Settings(
        ENVIRONMENT="development",
        DATABASE_URL=database_url,
        SECRET_KEY="a" * 32,
        PAYMENT_WEBHOOK_SECRET=None,
        ALLOWED_ORIGINS="http://localhost:3000",
    )

    assert settings.DATABASE_URL == expected_url


def test_database_url_preserves_encoded_password_without_double_encoding() -> None:
    """Rebuilding a URL decodes then safely re-encodes special password characters once."""
    settings = Settings(
        ENVIRONMENT="development",
        DATABASE_URL=(
            "postgresql+psycopg://postgres:p%40ss%3Aword@"
            "db.example.supabase.co:5432/postgres?sslmode=require"
        ),
        SECRET_KEY="a" * 32,
        PAYMENT_WEBHOOK_SECRET=None,
        ALLOWED_ORIGINS="http://localhost:3000",
    )

    parsed = make_url(settings.DATABASE_URL)
    assert parsed.password == "p@ss:word"
    assert parsed.host == "db.example.supabase.co"
    assert parsed.query["sslmode"] == "require"


def test_payment_webhook_is_disabled_without_secret() -> None:
    """Webhook endpoint fails closed when no payment signing secret is configured."""
    disabled_payment_settings = Settings(
        ENVIRONMENT="production",
        DATABASE_URL="postgresql+psycopg://u:p@localhost:5432/prod",
        SECRET_KEY="a" * 40,
        PAYMENT_WEBHOOK_SECRET=None,
        ALLOWED_ORIGINS="https://admin.bwp.example.org",
        MOCK_MODE=False,
    )
    mock_session = MagicMock()

    def override_get_db():
        yield mock_session

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = lambda: disabled_payment_settings
    try:
        with TestClient(app) as client:
            response = client.post("/api/v1/payments/webhooks/MOCK", content=b"{}")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 503
    assert response.json()["error"]["message"] == "Payment webhook secret is not configured."
