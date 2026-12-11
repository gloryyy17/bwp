"""M10 tests: PII-safe JSON logging and admin re-authentication for sensitive actions."""

import json
import logging
import os
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from jose import jwt
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

os.environ.setdefault("ENVIRONMENT", "testing")
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://bwp_user:super_secret_db_pass@localhost:5432/bwp_test_db",
)
os.environ.setdefault("SECRET_KEY", "test-only-jwt-secret-key-at-least-32-chars")
os.environ.setdefault("PAYMENT_WEBHOOK_SECRET", "test-only-webhook-secret-at-least-32-chars")
os.environ.setdefault("ALLOWED_ORIGINS", "http://localhost:3000")
os.environ.setdefault("MOCK_MODE", "true")

from app.core.config import get_settings  # noqa: E402
from app.core.database import Base, get_db  # noqa: E402
from app.core.logging import PIISafeJSONFormatter, redact_pii, sanitize_log_value  # noqa: E402
from app.main import app  # noqa: E402
from app.models.access import Role, UserRole  # noqa: E402
from app.models.user import AccountStatus, KYCStatus, User  # noqa: E402


@pytest.fixture()
def db_session() -> Session:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _register_sqlite_funcs(dbapi_conn: object, _record: object) -> None:
        dbapi_conn.create_function("char_length", 1, len)  # type: ignore[attr-defined]
        dbapi_conn.create_function("btrim", 1, str.strip)  # type: ignore[attr-defined]

    Base.metadata.create_all(bind=engine)
    testing_session = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    session = testing_session()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session: Session) -> TestClient:
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


def _make_token(
    user_id: uuid.UUID,
    scope: str | None = None,
    minutes_delta: int = 15,
) -> str:
    settings = get_settings()
    payload: dict[str, object] = {
        "sub": str(user_id),
        "exp": datetime.now(UTC) + timedelta(minutes=minutes_delta),
    }
    if scope:
        payload["scope"] = scope
    return jwt.encode(
        payload,
        settings.SECRET_KEY.get_secret_value(),
        algorithm=settings.JWT_ALGORITHM,
    )


def _create_user(db: Session, email: str, role_name: str) -> User:
    role = db.scalar(select(Role).where(Role.name == role_name))
    if role is None:
        role = Role(name=role_name, description=f"{role_name} role")
        db.add(role)
        db.flush()

    user = User(
        full_name=f"Synthetic {role_name}",
        email=email,
        password_hash="synthetic-hash-not-for-prod",
        kyc_status=KYCStatus.APPROVED,
        account_status=AccountStatus.ACTIVE,
    )
    db.add(user)
    db.flush()
    db.add(UserRole(user_id=user.id, role_id=role.id))
    db.commit()
    db.refresh(user)
    return user


def test_pii_safe_json_logging_redacts_secrets_and_pii() -> None:
    raw = (
        "User donor.test@example.org phone +91 9876543210 PAN ABCDE1234F "
        "Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.abc.def "
        "url=https://private-kyc.bwp.local/kyc/pan.pdf?expires=300&sig=deadbeef"
    )
    scrubbed = redact_pii(raw)
    assert "donor.test@example.org" not in scrubbed
    assert "9876543210" not in scrubbed
    assert "ABCDE1234F" not in scrubbed
    assert "eyJhbGciOiJIUzI1NiJ9" not in scrubbed
    assert "deadbeef" not in scrubbed
    assert "[REDACTED_EMAIL]" in scrubbed
    assert "[REDACTED_PHONE]" in scrubbed
    assert "[REDACTED_PAN]" in scrubbed
    assert "[REDACTED_URL]" in scrubbed

    sanitized_dict = sanitize_log_value(
        {"email": "a@b.com", "presigned_url": "https://x/y", "safe": "ok"}
    )
    assert sanitized_dict == {
        "email": "[REDACTED]",
        "presigned_url": "[REDACTED]",
        "safe": "ok",
    }

    formatter = PIISafeJSONFormatter()
    record = logging.LogRecord(
        name="bwp.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Attempt for %s",
        args=("secret.user@example.org",),
        exc_info=None,
    )
    record.request_id = "req-123"
    parsed = json.loads(formatter.format(record))
    assert parsed["level"] == "INFO"
    assert parsed["request_id"] == "req-123"
    assert "secret.user@example.org" not in parsed["message"]
    assert "[REDACTED_EMAIL]" in parsed["message"]


def test_admin_reauth_required_for_sensitive_actions(
    client: TestClient, db_session: Session
) -> None:
    admin = _create_user(db_session, "admin_reauth@example.org", "ADMIN")
    donor = _create_user(db_session, "donor_reauth@example.org", "DONOR")
    auth_header = {"Authorization": f"Bearer {_make_token(admin.id)}"}

    # Missing re-auth token -> 403
    no_reauth = client.patch(
        f"/api/v1/admin/users/{donor.id}/status",
        json={"account_status": "SUSPENDED"},
        headers=auth_header,
    )
    assert no_reauth.status_code == 403

    # Wrong scope -> 403
    wrong_scope = client.patch(
        f"/api/v1/admin/users/{donor.id}/status",
        json={"account_status": "SUSPENDED"},
        headers={**auth_header, "X-Admin-Reauth-Token": _make_token(admin.id, scope="other")},
    )
    assert wrong_scope.status_code == 403

    # Mismatched user -> 403
    wrong_user = client.patch(
        f"/api/v1/admin/users/{donor.id}/status",
        json={"account_status": "SUSPENDED"},
        headers={
            **auth_header,
            "X-Admin-Reauth-Token": _make_token(donor.id, scope="admin_reauth"),
        },
    )
    assert wrong_user.status_code == 403

    # Expired token -> 403
    expired = client.patch(
        f"/api/v1/admin/users/{donor.id}/status",
        json={"account_status": "SUSPENDED"},
        headers={
            **auth_header,
            "X-Admin-Reauth-Token": _make_token(admin.id, scope="admin_reauth", minutes_delta=-5),
        },
    )
    assert expired.status_code == 403

    # Valid re-auth token -> 200
    valid = client.patch(
        f"/api/v1/admin/users/{donor.id}/status",
        json={"account_status": "SUSPENDED", "remarks": "Re-auth verified"},
        headers={
            **auth_header,
            "X-Admin-Reauth-Token": _make_token(admin.id, scope="admin_reauth"),
        },
    )
    assert valid.status_code == 200
    assert valid.json()["account_status"] == "SUSPENDED"


def test_dev_auth_stub_off_by_default_and_works_when_enabled(
    client: TestClient, db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    user = _create_user(db_session, "devstub@example.org", "KYC_REVIEWER")

    # Off by default -> 401 even with X-Dev-User-Id header
    default_resp = client.get(
        "/api/v1/kyc/queue",
        headers={"X-Dev-User-Id": str(user.id), "X-Dev-Roles": "KYC_REVIEWER"},
    )
    assert default_resp.status_code == 401

    # Enabled in non-production -> 200
    monkeypatch.setenv("DEV_AUTH_STUB_ENABLED", "true")
    get_settings.cache_clear()
    try:
        enabled_resp = client.get(
            "/api/v1/kyc/queue",
            headers={"X-Dev-User-Id": str(user.id)},
        )
        assert enabled_resp.status_code == 200
    finally:
        monkeypatch.delenv("DEV_AUTH_STUB_ENABLED", raising=False)
        get_settings.cache_clear()
