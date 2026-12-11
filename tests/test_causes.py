"""M4 tests: causes, en/mr/hi translations, approved-only impact examples, 6-cause seeder."""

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
from app.models.cause import CauseStatusHistory  # noqa: E402
from app.models.donation import DonationAllocation, DonationIntent, DonationIntentStatus  # noqa: E402
from app.models.ledger import LedgerEntry, LedgerEntryType  # noqa: E402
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


def test_seed_six_causes_and_locales(client: TestClient, db_session: Session) -> None:
    _donor, donor_headers = _create_user_with_role(db_session, "donor2@example.org", "DONOR")
    _admin, admin_headers = _create_user_with_role(db_session, "admin2@example.org", "ADMIN")

    assert client.post("/api/v1/causes/seed", headers=donor_headers).status_code == 403

    seed_resp = client.post("/api/v1/causes/seed", headers=admin_headers)
    assert seed_resp.status_code == 200
    assert seed_resp.json() == {"created": 6}

    # Idempotent second run
    seed_again = client.post("/api/v1/causes/seed", headers=admin_headers)
    assert seed_again.status_code == 200
    assert seed_again.json() == {"created": 0}

    en_list = client.get("/api/v1/causes?locale=en").json()
    mr_list = client.get("/api/v1/causes?locale=mr").json()
    hi_list = client.get("/api/v1/causes?locale=hi").json()
    assert en_list["total"] == 6
    assert mr_list["total"] == 6
    assert hi_list["total"] == 6
    assert en_list["items"][0]["locale"] == "en"
    assert mr_list["items"][0]["locale"] == "mr"
    assert hi_list["items"][0]["locale"] == "hi"
    assert en_list["items"][0]["title"] != mr_list["items"][0]["title"]


def test_cause_crud_translations_and_approved_only_impact(
    client: TestClient, db_session: Session
) -> None:
    _donor, donor_headers = _create_user_with_role(db_session, "donor3@example.org", "DONOR")
    cm, cm_headers = _create_user_with_role(db_session, "cm@example.org", "CONTENT_MANAGER")
    _admin, admin_headers = _create_user_with_role(db_session, "admin3@example.org", "ADMIN")
    admin_reauth_headers = {
        **admin_headers,
        "X-Admin-Reauth-Token": _make_token(_admin.id, scope="admin_reauth"),
    }

    # Donor cannot create cause
    create_payload = {
        "organization_user_id": str(cm.id),
        "title": "Synthetic Library Fund",
        "description": "Community reading room books.",
        "category": "Education",
        "min_allocation_paise": 10000,
    }
    assert (
        client.post("/api/v1/causes", json=create_payload, headers=donor_headers).status_code == 403
    )

    created = client.post("/api/v1/causes", json=create_payload, headers=cm_headers)
    assert created.status_code == 201
    cause_id = created.json()["id"]

    # Upsert Marathi translation
    mr_resp = client.put(
        f"/api/v1/causes/{cause_id}/translations/mr",
        json={
            "title": "सामुदायिक वाचनालय निधी",
            "description": "वाचनालयासाठी पुस्तके.",
            "category_label": "शिक्षण",
        },
        headers=cm_headers,
    )
    assert mr_resp.status_code == 200
    assert mr_resp.json()["locale"] == "mr"

    # Impact example must be > 0 paise
    bad_impact = client.post(
        f"/api/v1/causes/{cause_id}/impact-examples",
        json={
            "locale": "en",
            "title": "Invalid zero amount",
            "description": "Should fail",
            "amount_paise": 0,
        },
        headers=cm_headers,
    )
    assert bad_impact.status_code == 422

    # Create PENDING impact example
    impact_resp = client.post(
        f"/api/v1/causes/{cause_id}/impact-examples",
        json={
            "locale": "en",
            "title": "5 Marathi storybooks",
            "description": "Provides 5 illustrated books for children.",
            "amount_paise": 50000,
        },
        headers=cm_headers,
    )
    assert impact_resp.status_code == 201
    example_id = impact_resp.json()["id"]
    assert impact_resp.json()["status"] == "PENDING"

    # Public detail must NOT expose PENDING impact examples
    public_before = client.get(f"/api/v1/causes/{cause_id}?locale=mr")
    assert public_before.status_code == 200
    assert public_before.json()["title"] == "सामुदायिक वाचनालय निधी"
    assert public_before.json()["approved_impact_examples"] == []

    # Content manager cannot approve impact example; only ADMIN can
    assert (
        client.post(
            f"/api/v1/causes/impact-examples/{example_id}/decide",
            json={"status": "APPROVED"},
            headers=cm_headers,
        ).status_code
        == 403
    )

    approve_resp = client.post(
        f"/api/v1/causes/impact-examples/{example_id}/decide",
        json={"status": "APPROVED"},
        headers=admin_reauth_headers,
    )
    assert approve_resp.status_code == 200
    assert approve_resp.json()["status"] == "APPROVED"

    # Public detail now exposes the approved impact example
    public_after = client.get(f"/api/v1/causes/{cause_id}?locale=en")
    assert len(public_after.json()["approved_impact_examples"]) == 1
    assert public_after.json()["approved_impact_examples"][0]["amount_paise"] == 50000

    # Update cause status to PAUSED and verify CauseStatusHistory + AuditEvent
    patch_resp = client.patch(
        f"/api/v1/causes/{cause_id}",
        json={"status": "PAUSED", "remarks": "Seasonal pause"},
        headers=admin_headers,
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["status"] == "PAUSED"

    history = list(
        db_session.scalars(
            select(CauseStatusHistory).where(CauseStatusHistory.cause_id == uuid.UUID(cause_id))
        ).all()
    )
    assert len(history) == 2

    audit_actions = set(db_session.scalars(select(AuditEvent.action)).all())
    assert "CAUSE_CREATED" in audit_actions
    assert "CAUSE_TRANSLATION_UPSERTED" in audit_actions
    assert "IMPACT_EXAMPLE_APPROVED" in audit_actions
    assert "CAUSE_UPDATED" in audit_actions


def test_cause_aggregate_financials_and_utilization_reports(
    client: TestClient, db_session: Session
) -> None:
    donor, _ = _create_user_with_role(db_session, "donor_fin@example.org", "DONOR")
    cm, cm_headers = _create_user_with_role(db_session, "cm_fin@example.org", "CONTENT_ADMIN")
    admin, admin_headers = _create_user_with_role(
        db_session, "admin_fin@example.org", "SUPER_ADMIN"
    )
    admin_reauth_headers = {
        **admin_headers,
        "X-Admin-Reauth-Token": _make_token(admin.id, scope="admin_reauth"),
    }

    created = client.post(
        "/api/v1/causes",
        json={
            "organization_user_id": str(cm.id),
            "title": "Water Filter Fund",
            "description": "Clean drinking water.",
            "category": "Water & Sanitation",
            "min_allocation_paise": 10000,
        },
        headers=cm_headers,
    )
    assert created.status_code == 201
    cause_id = uuid.UUID(created.json()["id"])

    # 1. Credited donation allocation (50,000 paise) + pending (30,000 paise)
    paid_intent = DonationIntent(
        user_id=donor.id,
        idempotency_key="idem-paid-1",
        amount_paise=50000,
        currency="INR",
        status=DonationIntentStatus.PAID,
    )
    pending_intent = DonationIntent(
        user_id=donor.id,
        idempotency_key="idem-pending-1",
        amount_paise=30000,
        currency="INR",
        status=DonationIntentStatus.PENDING_PAYMENT,
    )
    db_session.add_all([paid_intent, pending_intent])
    db_session.flush()
    db_session.add_all(
        [
            DonationAllocation(
                donation_intent_id=paid_intent.id,
                cause_id=cause_id,
                amount_paise=50000,
            ),
            DonationAllocation(
                donation_intent_id=pending_intent.id,
                cause_id=cause_id,
                amount_paise=30000,
            ),
            LedgerEntry(
                donation_intent_id=paid_intent.id,
                entry_type=LedgerEntryType.CREDIT,
                amount_paise=50000,
                reference="LEDGER-WATER-1",
            ),
        ]
    )
    db_session.commit()

    # Submit utilization report (20,000 paise) -> starts SUBMITTED
    rep_resp = client.post(
        f"/api/v1/causes/{cause_id}/utilization-reports",
        json={
            "report_title": "Q1 Filter Purchase",
            "description": "Purchased 2 gravity filters.",
            "amount_spent_paise": 20000,
            "evidence_reference": "reports/q1-filters.pdf",
        },
        headers=cm_headers,
    )
    assert rep_resp.status_code == 201
    report_id = rep_resp.json()["id"]

    # Before verification: collected=50000, utilized=0, available=50000, no unverified reports
    pub_before = client.get(f"/api/v1/causes/{cause_id}").json()
    assert pub_before["total_collected_paise"] == 50000
    assert pub_before["total_utilized_paise"] == 0
    assert pub_before["available_balance_paise"] == 50000
    assert pub_before["verified_utilization_reports"] == []

    # Verify requires re-auth
    assert (
        client.post(
            f"/api/v1/causes/utilization-reports/{report_id}/decide",
            json={"status": "VERIFIED"},
            headers=admin_headers,
        ).status_code
        == 403
    )

    verify_resp = client.post(
        f"/api/v1/causes/utilization-reports/{report_id}/decide",
        json={"status": "VERIFIED"},
        headers=admin_reauth_headers,
    )
    assert verify_resp.status_code == 200
    assert verify_resp.json()["status"] == "VERIFIED"

    # After verification: collected=50000, utilized=20000, available=30000, 1 report
    pub_after = client.get(f"/api/v1/causes/{cause_id}").json()
    assert pub_after["total_collected_paise"] == 50000
    assert pub_after["total_utilized_paise"] == 20000
    assert pub_after["available_balance_paise"] == 30000
    assert len(pub_after["verified_utilization_reports"]) == 1
    assert "donor_fin@example.org" not in str(pub_after)
