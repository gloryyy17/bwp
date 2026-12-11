"""M3 KYC backend tests: submission, configurable fields, RBAC, 5-min presigned URLs, audit."""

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
from app.main import app  # noqa: E402
from app.models.access import Role, UserRole  # noqa: E402
from app.models.audit import AuditEvent  # noqa: E402
from app.models.kyc import KYCReviewEvent  # noqa: E402
from app.models.user import AccountStatus, KYCStatus, User  # noqa: E402
from app.services.kyc import is_kyc_approved  # noqa: E402
from app.services.storage import KYC_PRESIGNED_TTL_SECONDS, generate_kyc_presigned_url  # noqa: E402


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


def _make_token(user_id: uuid.UUID, scope: str | None = None) -> str:
    settings = get_settings()
    payload: dict[str, object] = {
        "sub": str(user_id),
        "exp": datetime.now(UTC) + timedelta(minutes=15),
    }
    if scope:
        payload["scope"] = scope
    return jwt.encode(
        payload,
        settings.SECRET_KEY.get_secret_value(),
        algorithm=settings.JWT_ALGORITHM,
    )


def _create_user_with_role(db: Session, email: str, role_name: str) -> tuple[User, dict[str, str]]:
    role = db.scalar(select(Role).where(Role.name == role_name))
    if role is None:
        role = Role(name=role_name, description=f"{role_name} role")
        db.add(role)
        db.flush()

    user = User(
        full_name=f"Synthetic {role_name}",
        email=email,
        password_hash="synthetic-hash-not-for-prod",
        kyc_status=KYCStatus.PENDING,
        account_status=AccountStatus.ACTIVE,
    )
    db.add(user)
    db.flush()
    db.add(UserRole(user_id=user.id, role_id=role.id))
    db.commit()
    db.refresh(user)
    return user, {"Authorization": f"Bearer {_make_token(user.id)}"}


def test_presigned_url_constraints() -> None:
    url, ttl = generate_kyc_presigned_url("kyc/user-1/pan.pdf")
    assert ttl == KYC_PRESIGNED_TTL_SECONDS == 300
    assert "expires=" in url and "sig=" in url

    with pytest.raises(ValueError):
        generate_kyc_presigned_url("https://public-bucket.example.com/pan.pdf")

    with pytest.raises(ValueError):
        generate_kyc_presigned_url("kyc/user-1/pan.pdf", ttl_seconds=301)


def test_kyc_end_to_end_and_rbac(client: TestClient, db_session: Session) -> None:
    donor, donor_headers = _create_user_with_role(db_session, "donor@example.org", "DONOR")
    reviewer, reviewer_headers = _create_user_with_role(
        db_session, "reviewer@example.org", "KYC_REVIEWER"
    )
    _admin, admin_headers = _create_user_with_role(db_session, "admin@example.org", "ADMIN")
    admin_reauth_headers = {
        **admin_headers,
        "X-Admin-Reauth-Token": _make_token(_admin.id, scope="admin_reauth"),
    }

    # Unauthenticated blocked
    assert client.get("/api/v1/kyc/status").status_code == 401
    assert client.get("/api/v1/kyc/queue").status_code == 401

    # Donor cannot update configurable fields or access reviewer queue
    fields_payload = {
        "fields": [
            {
                "field_key": "pan_number",
                "label": "PAN Number",
                "field_type": "text",
                "required": True,
                "is_active": True,
                "display_order": 1,
                "validation_regex": r"^[A-Z]{5}[0-9]{4}[A-Z]$",
            },
            {
                "field_key": "city",
                "label": "City",
                "field_type": "text",
                "required": False,
                "is_active": True,
                "display_order": 2,
            },
        ]
    }
    assert (
        client.put("/api/v1/kyc/fields", json=fields_payload, headers=donor_headers).status_code
        == 403
    )
    assert client.get("/api/v1/kyc/queue", headers=donor_headers).status_code == 403

    # Admin configures KYC fields (requires re-auth)
    cfg_resp = client.put("/api/v1/kyc/fields", json=fields_payload, headers=admin_reauth_headers)
    assert cfg_resp.status_code == 200
    assert len(cfg_resp.json()["fields"]) == 2

    # Public URL rejected
    bad_url = client.post(
        "/api/v1/kyc/submit",
        json={
            "document_type": "PAN",
            "document_reference": "https://evil.example.com/pan.pdf",
            "submitted_data": {"pan_number": "ABCDE1234F"},
        },
        headers=donor_headers,
    )
    assert bad_url.status_code == 422

    # Missing required field rejected
    missing_field = client.post(
        "/api/v1/kyc/submit",
        json={
            "document_type": "PAN",
            "document_reference": "kyc/synthetic/donor-1/pan.pdf",
            "submitted_data": {},
        },
        headers=donor_headers,
    )
    assert missing_field.status_code == 422

    # Invalid regex rejected
    bad_regex = client.post(
        "/api/v1/kyc/submit",
        json={
            "document_type": "PAN",
            "document_reference": "kyc/synthetic/donor-1/pan.pdf",
            "submitted_data": {"pan_number": "INVALID"},
        },
        headers=donor_headers,
    )
    assert bad_regex.status_code == 422

    # Valid submission
    submit_resp = client.post(
        "/api/v1/kyc/submit",
        json={
            "document_type": "PAN",
            "document_reference": "kyc/synthetic/donor-1/pan.pdf",
            "submitted_data": {"pan_number": "ABCDE1234F", "city": "Nagpur"},
        },
        headers=donor_headers,
    )
    assert submit_resp.status_code == 201
    submission_id = submit_resp.json()["id"]
    assert not is_kyc_approved(db_session, donor.id)

    # Donor status check
    status_resp = client.get("/api/v1/kyc/status", headers=donor_headers)
    assert status_resp.status_code == 200
    assert status_resp.json()["kyc_status"] == "SUBMITTED"
    assert status_resp.json()["is_approved"] is False

    # Reviewer inspects queue and review endpoint (5-min presigned URL)
    queue_resp = client.get("/api/v1/kyc/queue", headers=reviewer_headers)
    assert queue_resp.status_code == 200
    assert queue_resp.json()["total"] == 1
    assert queue_resp.json()["items"][0]["submission_id"] == submission_id

    review_resp = client.get(f"/api/v1/kyc/submissions/{submission_id}", headers=reviewer_headers)
    assert review_resp.status_code == 200
    review_body = review_resp.json()
    assert review_body["presigned_url_expires_in_seconds"] == 300
    assert "kyc/synthetic/donor-1/pan.pdf" in review_body["document_presigned_url"]

    # Request correction requires remarks
    no_remarks = client.post(
        f"/api/v1/kyc/submissions/{submission_id}/decide",
        json={"action": "REQUEST_CORRECTION"},
        headers=reviewer_headers,
    )
    assert no_remarks.status_code == 422

    # Request correction succeeds
    corr_resp = client.post(
        f"/api/v1/kyc/submissions/{submission_id}/decide",
        json={"action": "REQUEST_CORRECTION", "remarks": "Blurry scan, please re-upload."},
        headers=reviewer_headers,
    )
    assert corr_resp.status_code == 200
    assert corr_resp.json()["status"] == "CORRECTION_REQUIRED"
    assert not is_kyc_approved(db_session, donor.id)

    # Approve submission
    approve_resp = client.post(
        f"/api/v1/kyc/submissions/{submission_id}/decide",
        json={"action": "APPROVE", "remarks": "Verified synthetic PAN."},
        headers=reviewer_headers,
    )
    assert approve_resp.status_code == 200
    assert approve_resp.json()["status"] == "APPROVED"

    db_session.expire_all()
    assert is_kyc_approved(db_session, donor.id) is True

    # Verify review events and audit events recorded
    review_events = list(
        db_session.scalars(
            select(KYCReviewEvent).where(KYCReviewEvent.submission_id == uuid.UUID(submission_id))
        ).all()
    )
    assert len(review_events) == 2
    assert review_events[0].reviewer_user_id == reviewer.id

    audit_actions = list(
        db_session.scalars(select(AuditEvent.action).order_by(AuditEvent.created_at.asc())).all()
    )
    assert "KYC_FIELDS_UPDATED" in audit_actions
    assert "KYC_SUBMITTED" in audit_actions
    assert "KYC_REQUEST_CORRECTION" in audit_actions
    assert "KYC_APPROVE" in audit_actions
