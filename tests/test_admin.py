"""M7 part 2 backend tests: overview, users, referrals, read-only ledger, audit log."""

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
from app.models.donation import DonationIntent, DonationIntentStatus  # noqa: E402
from app.models.ledger import LedgerEntry, LedgerEntryType  # noqa: E402
from app.models.referral import ReferralCode, ReferralRedemption  # noqa: E402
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
        kyc_status=KYCStatus.APPROVED,
        account_status=AccountStatus.ACTIVE,
    )
    db.add(user)
    db.flush()
    db.add(UserRole(user_id=user.id, role_id=role.id))
    db.commit()
    db.refresh(user)
    return user, {"Authorization": f"Bearer {_make_token(user.id)}"}


def test_admin_overview_users_referrals_ledger_audit(
    client: TestClient, db_session: Session
) -> None:
    donor, donor_headers = _create_user_with_role(db_session, "donor4@example.org", "DONOR")
    auditor, auditor_headers = _create_user_with_role(
        db_session, "auditor@example.org", "FINANCE_AUDITOR"
    )
    admin, admin_headers = _create_user_with_role(db_session, "admin4@example.org", "ADMIN")
    admin_reauth_headers = {
        **admin_headers,
        "X-Admin-Reauth-Token": _make_token(admin.id, scope="admin_reauth"),
    }

    # Seed synthetic referral + ledger entry
    ref = ReferralCode(user_id=donor.id, code="SYNTH100", is_active=True)
    db_session.add(ref)
    db_session.flush()
    db_session.add(ReferralRedemption(referral_code_id=ref.id, referred_user_id=auditor.id))

    intent = DonationIntent(
        user_id=donor.id,
        idempotency_key="idem-synth-1",
        amount_paise=50000,
        currency="INR",
        status=DonationIntentStatus.PAID,
    )
    db_session.add(intent)
    db_session.flush()
    db_session.add(
        LedgerEntry(
            donation_intent_id=intent.id,
            entry_type=LedgerEntryType.CREDIT,
            amount_paise=50000,
            reference="LEDGER-SYNTH-1",
        )
    )
    db_session.commit()

    # Donor blocked from all admin endpoints
    assert client.get("/api/v1/admin/overview", headers=donor_headers).status_code == 403
    assert client.get("/api/v1/admin/users", headers=donor_headers).status_code == 403
    assert client.get("/api/v1/admin/ledger", headers=donor_headers).status_code == 403

    # Finance auditor can view overview, ledger, audit-events, but NOT users or referrals
    assert client.get("/api/v1/admin/overview", headers=auditor_headers).status_code == 200
    assert client.get("/api/v1/admin/users", headers=auditor_headers).status_code == 403
    assert client.get("/api/v1/admin/referrals", headers=auditor_headers).status_code == 403

    ledger_resp = client.get("/api/v1/admin/ledger", headers=auditor_headers)
    assert ledger_resp.status_code == 200
    assert ledger_resp.json()["total"] == 1
    assert ledger_resp.json()["items"][0]["amount_paise"] == 50000

    # Admin overview
    ov = client.get("/api/v1/admin/overview", headers=admin_headers).json()
    assert ov["total_users"] == 3
    assert ov["total_donated_paise"] == 50000

    # Admin referrals
    refs = client.get("/api/v1/admin/referrals", headers=admin_headers).json()
    assert refs["total"] == 1
    assert refs["items"][0]["code"] == "SYNTH100"
    assert refs["items"][0]["redemption_count"] == 1

    # Admin suspends donor -> AuditEvent created (requires re-auth)
    patch_user = client.patch(
        f"/api/v1/admin/users/{donor.id}/status",
        json={"account_status": "SUSPENDED", "remarks": "Synthetic suspension test"},
        headers=admin_reauth_headers,
    )
    assert patch_user.status_code == 200
    assert patch_user.json()["account_status"] == "SUSPENDED"

    # Admin cannot suspend self
    self_suspend = client.patch(
        f"/api/v1/admin/users/{admin.id}/status",
        json={"account_status": "SUSPENDED"},
        headers=admin_reauth_headers,
    )
    assert self_suspend.status_code == 409

    # Audit log lists USER_ACCOUNT_STATUS_UPDATED
    audit_resp = client.get(
        "/api/v1/admin/audit-events?action=USER_ACCOUNT_STATUS_UPDATED",
        headers=auditor_headers,
    )
    assert audit_resp.status_code == 200
    assert audit_resp.json()["total"] == 1
    assert audit_resp.json()["items"][0]["entity_id"] == str(donor.id)

    events = list(db_session.scalars(select(AuditEvent)).all())
    assert len(events) == 1
