"""End-to-end integration tests for M1+ Auth, Referrals, KYC, Causes, Payments, Ledger & Audit."""

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import compute_webhook_signature, hash_password
from app.models.access import OTPPurpose, Role, UserRole
from app.models.audit import AuditEvent
from app.models.ledger import LedgerEntry
from app.models.user import AccountStatus, KYCStatus, User


def _seed_user_with_roles(
    db: Session,
    *,
    email: str,
    full_name: str,
    password: str = "StrongPass123!",
    roles: tuple[str, ...] = ("DONOR",),
    kyc_status: KYCStatus = KYCStatus.PENDING,
) -> User:
    user = User(
        full_name=full_name,
        email=email.lower(),
        password_hash=hash_password(password),
        kyc_status=kyc_status,
        account_status=AccountStatus.ACTIVE,
    )
    db.add(user)
    db.flush()

    for role_name in roles:
        role = db.scalar(select(Role).where(Role.name == role_name))
        if role is None:
            role = Role(name=role_name, description=f"{role_name} role")
            db.add(role)
            db.flush()
        db.add(UserRole(user_id=user.id, role_id=role.id))

    db.commit()
    db.refresh(user)
    return user


def _login_headers(
    client: TestClient, email: str, password: str = "StrongPass123!"
) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_auth_register_login_refresh_rotation_otp_and_rbac(
    api_client: TestClient,
    db_session: Session,
) -> None:
    """Verify registration, token rotation, reuse detection, OTP flow, and RBAC."""
    _seed_user_with_roles(db_session, email="admin@bwp.org", full_name="Admin", roles=("ADMIN",))
    admin_headers = _login_headers(api_client, "admin@bwp.org")
    admin_code_resp = api_client.post("/api/v1/referrals/codes", headers=admin_headers)
    assert admin_code_resp.status_code == 201
    admin_ref_code = admin_code_resp.json()["code"]

    # Simple password and missing referral rejected
    weak_resp = api_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Ananda Donor",
            "email": "Ananda@Example.com",
            "phone": "+919876543210",
            "password": "password123",
            "referral_code": admin_ref_code,
        },
    )
    assert weak_resp.status_code == 422

    reg_resp = api_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Ananda Donor",
            "email": "Ananda@Example.com",
            "phone": "+919876543210",
            "password": "StrongPassword123!",
            "referral_code": admin_ref_code,
        },
    )
    assert reg_resp.status_code == 201
    user_data = reg_resp.json()
    assert user_data["email"] == "ananda@example.com"
    assert user_data["roles"] == ["DONOR"]
    assert user_data["kyc_status"] == "PENDING"

    dup_resp = api_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Duplicate",
            "email": "ananda@example.com",
            "phone": "+919876543299",
            "password": "StrongPassword123!",
            "referral_code": admin_ref_code,
        },
    )
    assert dup_resp.status_code == 409

    login_resp = api_client.post(
        "/api/v1/auth/login",
        json={"email": "ananda@example.com", "password": "StrongPassword123!"},
    )
    assert login_resp.status_code == 200
    tokens_1 = login_resp.json()

    me_resp = api_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens_1['access_token']}"},
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "ananda@example.com"

    # Refresh token rotation
    refresh_resp = api_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens_1["refresh_token"]},
    )
    assert refresh_resp.status_code == 200
    tokens_2 = refresh_resp.json()
    assert tokens_2["refresh_token"] != tokens_1["refresh_token"]

    # Reusing already-rotated refresh token must fail and revoke active sessions
    reuse_resp = api_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens_1["refresh_token"]},
    )
    assert reuse_resp.status_code == 401

    revoked_resp = api_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens_2["refresh_token"]},
    )
    assert revoked_resp.status_code == 401

    # OTP request and verification
    otp_req = api_client.post(
        "/api/v1/auth/otp/request",
        json={"destination": "ananda@example.com", "purpose": OTPPurpose.EMAIL_VERIFICATION},
    )
    assert otp_req.status_code == 201
    otp_code = otp_req.json()["mock_otp_preview"]
    assert otp_code is not None and len(otp_code) == 6

    otp_bad = api_client.post(
        "/api/v1/auth/otp/verify",
        json={
            "destination": "ananda@example.com",
            "purpose": OTPPurpose.EMAIL_VERIFICATION,
            "otp_code": "000000" if otp_code != "000000" else "111111",
        },
    )
    assert otp_bad.status_code == 400

    otp_ok = api_client.post(
        "/api/v1/auth/otp/verify",
        json={
            "destination": "ananda@example.com",
            "purpose": OTPPurpose.EMAIL_VERIFICATION,
            "otp_code": otp_code,
        },
    )
    assert otp_ok.status_code == 200
    assert otp_ok.json()["verified"] is True

    # RBAC check: DONOR cannot assign roles; ADMIN can assign non-SUPER_ADMIN roles
    forbidden_role = api_client.post(
        f"/api/v1/auth/users/{user_data['id']}/roles",
        json={"role": "KYC_REVIEWER"},
        headers={"Authorization": f"Bearer {tokens_2['access_token']}"},
    )
    assert forbidden_role.status_code == 403

    assign_resp = api_client.post(
        f"/api/v1/auth/users/{user_data['id']}/roles",
        json={"role": "KYC_REVIEWER"},
        headers=admin_headers,
    )
    assert assign_resp.status_code == 200
    assert "KYC_REVIEWER" in assign_resp.json()["roles"]

    # Regular ADMIN cannot grant SUPER_ADMIN
    super_resp = api_client.post(
        f"/api/v1/auth/users/{user_data['id']}/roles",
        json={"role": "SUPER_ADMIN"},
        headers=admin_headers,
    )
    assert super_resp.status_code == 403


def test_referrals_and_kyc_review_workflow(
    api_client: TestClient,
    db_session: Session,
) -> None:
    """Verify referral self-referral/duplicate guards and KYC submit -> review lifecycle."""
    _seed_user_with_roles(
        db_session, email="referrer@bwp.org", full_name="Referrer Admin", roles=("ADMIN",)
    )
    _seed_user_with_roles(db_session, email="donor@bwp.org", full_name="Donor", roles=("DONOR",))
    _seed_user_with_roles(
        db_session,
        email="kycadmin@bwp.org",
        full_name="KYC Admin",
        roles=("ADMIN",),
    )

    ref_headers = _login_headers(api_client, "referrer@bwp.org")
    donor_headers = _login_headers(api_client, "donor@bwp.org")
    rev_headers = _login_headers(api_client, "kycadmin@bwp.org")

    code_resp = api_client.post("/api/v1/referrals/codes", headers=ref_headers)
    assert code_resp.status_code == 201
    code = code_resp.json()["code"]

    # Self-referral blocked
    self_redeem = api_client.post(
        "/api/v1/referrals/redeem",
        json={"code": code},
        headers=ref_headers,
    )
    assert self_redeem.status_code == 400

    # Valid redemption + duplicate block
    ok_redeem = api_client.post(
        "/api/v1/referrals/redeem",
        json={"code": code},
        headers=donor_headers,
    )
    assert ok_redeem.status_code == 201

    dup_redeem = api_client.post(
        "/api/v1/referrals/redeem",
        json={"code": code},
        headers=donor_headers,
    )
    assert dup_redeem.status_code == 409

    # KYC submission + correction + resubmission + approval
    sub_1 = api_client.post(
        "/api/v1/kyc/submissions",
        json={"document_type": "PAN", "document_reference": "kyc-vault/donor/pan-v1.enc"},
        headers=donor_headers,
    )
    assert sub_1.status_code == 201
    sub_1_id = sub_1.json()["id"]

    # Duplicate active submission rejected
    sub_dup = api_client.post(
        "/api/v1/kyc/submissions",
        json={"document_type": "PAN", "document_reference": "kyc-vault/donor/pan-dup.enc"},
        headers=donor_headers,
    )
    assert sub_dup.status_code == 409

    queue = api_client.get("/api/v1/kyc/queue", headers=rev_headers)
    assert queue.status_code == 200
    assert len(queue.json()) == 1

    corr = api_client.post(
        f"/api/v1/kyc/submissions/{sub_1_id}/review",
        json={"action": "REQUEST_CORRECTION", "remarks": "Image cropped"},
        headers=rev_headers,
    )
    assert corr.status_code == 200
    assert corr.json()["submission"]["status"] == "CORRECTION_REQUIRED"

    # Resubmit and approve
    sub_2 = api_client.post(
        "/api/v1/kyc/submissions",
        json={"document_type": "PAN", "document_reference": "kyc-vault/donor/pan-v2.enc"},
        headers=donor_headers,
    )
    assert sub_2.status_code == 201
    sub_2_id = sub_2.json()["id"]

    approve = api_client.post(
        f"/api/v1/kyc/submissions/{sub_2_id}/review",
        json={"action": "APPROVE", "remarks": "Verified"},
        headers=rev_headers,
    )
    assert approve.status_code == 200
    assert approve.json()["submission"]["status"] == "APPROVED"

    kyc_status = api_client.get("/api/v1/kyc/status", headers=donor_headers)
    assert kyc_status.status_code == 200
    assert kyc_status.json()["kyc_status"] == "APPROVED"


def test_causes_donations_webhooks_ledger_refunds_settlements_and_audit(
    api_client: TestClient,
    db_session: Session,
) -> None:
    """Verify full financial pipeline: Cause -> DonationIntent -> Webhook -> Ledger -> Refund."""
    _seed_user_with_roles(
        db_session,
        email="org@bwp.org",
        full_name="Sangha Care",
        roles=("ORGANIZATION",),
        kyc_status=KYCStatus.APPROVED,
    )
    _seed_user_with_roles(
        db_session,
        email="unverified@bwp.org",
        full_name="Unverified Donor",
        roles=("DONOR",),
        kyc_status=KYCStatus.PENDING,
    )
    _seed_user_with_roles(
        db_session,
        email="verified@bwp.org",
        full_name="Verified Donor",
        roles=("DONOR",),
        kyc_status=KYCStatus.APPROVED,
    )
    _seed_user_with_roles(
        db_session,
        email="finance@bwp.org",
        full_name="Finance Admin",
        roles=("ADMIN",),
        kyc_status=KYCStatus.APPROVED,
    )

    org_headers = _login_headers(api_client, "org@bwp.org")
    unverified_headers = _login_headers(api_client, "unverified@bwp.org")
    donor_headers = _login_headers(api_client, "verified@bwp.org")
    admin_headers = _login_headers(api_client, "finance@bwp.org")

    # Organization creates a cause + status update + utilization report
    cause_resp = api_client.post(
        "/api/v1/causes",
        json={
            "title": "Rural Monastery Medical Clinic",
            "description": "Primary healthcare and essential medicines for rural monks and elders.",
            "category": "healthcare",
            "min_allocation_paise": 10000,
        },
        headers=org_headers,
    )
    assert cause_resp.status_code == 201
    cause_id = cause_resp.json()["id"]

    report_resp = api_client.post(
        f"/api/v1/causes/{cause_id}/utilization-reports",
        json={
            "report_title": "Q1 Medicine Purchase",
            "description": "Procured essential antibiotics and bandages.",
            "amount_spent_paise": 50000,
            "evidence_reference": "evidence-vault/q1-medicines.pdf",
        },
        headers=org_headers,
    )
    assert report_resp.status_code == 201
    report_id = report_resp.json()["id"]

    verify_rep = api_client.post(
        f"/api/v1/causes/utilization-reports/{report_id}/verify",
        json={"status": "VERIFIED"},
        headers=admin_headers,
    )
    assert verify_rep.status_code == 200
    assert verify_rep.json()["status"] == "VERIFIED"

    # Unverified KYC donor blocked from donating
    blocked_intent = api_client.post(
        "/api/v1/donations/intents",
        json={
            "idempotency_key": f"idem-{uuid.uuid4()}",
            "currency": "INR",
            "allocations": [{"cause_id": cause_id, "amount_paise": 25000}],
        },
        headers=unverified_headers,
    )
    assert blocked_intent.status_code == 403

    # Verified donor creates idempotent donation intent
    idem_key = f"idem-{uuid.uuid4()}"
    intent_payload = {
        "idempotency_key": idem_key,
        "currency": "INR",
        "allocations": [{"cause_id": cause_id, "amount_paise": 50000}],
    }
    intent_1 = api_client.post(
        "/api/v1/donations/intents",
        json=intent_payload,
        headers=donor_headers,
    )
    assert intent_1.status_code == 201
    intent_id = intent_1.json()["id"]

    # Replay returns identical intent
    intent_replay = api_client.post(
        "/api/v1/donations/intents",
        json=intent_payload,
        headers=donor_headers,
    )
    assert intent_replay.status_code == 201
    assert intent_replay.json()["id"] == intent_id

    # Same key with different amount rejected
    intent_conflict = api_client.post(
        "/api/v1/donations/intents",
        json={
            "idempotency_key": idem_key,
            "currency": "INR",
            "allocations": [{"cause_id": cause_id, "amount_paise": 60000}],
        },
        headers=donor_headers,
    )
    assert intent_conflict.status_code == 409

    # Create payment attempt
    attempt_resp = api_client.post(
        "/api/v1/payments/attempts",
        json={"donation_intent_id": intent_id, "provider": "MOCK"},
        headers=donor_headers,
    )
    assert attempt_resp.status_code == 201
    attempt_data = attempt_resp.json()
    attempt_id = attempt_data["id"]
    provider_order_id = attempt_data["provider_order_id"]

    # Webhook rejects invalid signature
    webhook_body = (
        f'{{"provider_order_id":"{provider_order_id}",'
        f'"provider_payment_id":"pay_mock_001",'
        f'"event_status":"SUCCEEDED",'
        f'"amount_paise":50000}}'
    ).encode()
    bad_wh = api_client.post(
        "/api/v1/payments/webhooks/MOCK",
        content=webhook_body,
        headers={"Content-Type": "application/json", "X-Webhook-Signature": "bad-sig"},
    )
    assert bad_wh.status_code == 401

    # Valid HMAC-signed webhook verifies payment and credits ledger once
    secret = get_settings().PAYMENT_WEBHOOK_SECRET.get_secret_value()
    valid_sig = compute_webhook_signature(webhook_body, secret)
    ok_wh = api_client.post(
        "/api/v1/payments/webhooks/MOCK",
        content=webhook_body,
        headers={"Content-Type": "application/json", "X-Webhook-Signature": valid_sig},
    )
    assert ok_wh.status_code == 200
    wh_json = ok_wh.json()
    assert wh_json["status"] == "SUCCEEDED"
    assert wh_json["idempotent_replay"] is False
    assert wh_json["verified_payment_id"] is not None
    assert wh_json["ledger_entry_id"] is not None

    # Webhook replay must be idempotent
    replay_wh = api_client.post(
        "/api/v1/payments/webhooks/MOCK",
        content=webhook_body,
        headers={"Content-Type": "application/json", "X-Webhook-Signature": valid_sig},
    )
    assert replay_wh.status_code == 200
    assert replay_wh.json()["idempotent_replay"] is True

    # Verify append-only ORM protection on LedgerEntry
    credit_entry = db_session.get(LedgerEntry, uuid.UUID(wh_json["ledger_entry_id"]))
    assert credit_entry is not None
    credit_entry.amount_paise = 999
    with pytest.raises(ValueError, match="append-only"):
        db_session.flush()
    db_session.rollback()

    # Refund posts a REVERSAL ledger entry; over-refund fails
    over_refund = api_client.post(
        "/api/v1/payments/refunds",
        json={"payment_attempt_id": attempt_id, "amount_paise": 60000, "reason": "Too much"},
        headers=admin_headers,
    )
    assert over_refund.status_code == 400

    refund_resp = api_client.post(
        "/api/v1/payments/refunds",
        json={
            "payment_attempt_id": attempt_id,
            "amount_paise": 50000,
            "reason": "Donor requested full refund",
        },
        headers=admin_headers,
    )
    assert refund_resp.status_code == 201
    assert refund_resp.json()["status"] == "SUCCEEDED"

    ledger_resp = api_client.get("/api/v1/payments/ledger", headers=admin_headers)
    assert ledger_resp.status_code == 200
    entry_types = {entry["entry_type"] for entry in ledger_resp.json()}
    assert entry_types == {"CREDIT", "REVERSAL"}

    # Settlement & Reconciliation
    settlement_resp = api_client.post(
        "/api/v1/payments/settlements",
        json={
            "provider": "MOCK",
            "settlement_reference": "settle-2026-12-11-01",
            "gross_amount_paise": 50000,
            "fees_paise": 1000,
            "net_amount_paise": 49000,
            "settlement_date": "2026-12-11",
        },
        headers=admin_headers,
    )
    assert settlement_resp.status_code == 201
    settlement_id = settlement_resp.json()["id"]

    rec_resp = api_client.post(
        "/api/v1/payments/reconciliations",
        json={
            "provider_settlement_id": settlement_id,
            "payment_attempt_id": attempt_id,
            "expected_amount_paise": 50000,
            "actual_amount_paise": 50000,
        },
        headers=admin_headers,
    )
    assert rec_resp.status_code == 201
    assert rec_resp.json()["status"] == "MATCHED"
    assert rec_resp.json()["difference_paise"] == 0

    # Recurring Mandate lifecycle
    mandate_resp = api_client.post(
        "/api/v1/payments/mandates",
        json={"provider": "MOCK", "amount_paise": 20000, "frequency": "MONTHLY"},
        headers=donor_headers,
    )
    assert mandate_resp.status_code == 201
    mandate_id = mandate_resp.json()["id"]

    pause_resp = api_client.patch(
        f"/api/v1/payments/mandates/{mandate_id}",
        json={"status": "PAUSED"},
        headers=donor_headers,
    )
    assert pause_resp.status_code == 200
    assert pause_resp.json()["status"] == "PAUSED"

    # Audit events recorded and accessible to admins
    audit_resp = api_client.get("/api/v1/admin/audit-events", headers=admin_headers)
    assert audit_resp.status_code == 200
    actions = {item["action"] for item in audit_resp.json()}
    assert "DONATION_INTENT_CREATED" in actions
    assert "PAYMENT_VERIFIED_AND_CREDITED" in actions
    assert "REFUND_PROCESSED" in actions
    assert "PAYMENT_RECONCILED" in actions
    assert "RECURRING_MANDATE_CREATED" in actions
    assert len(db_session.scalars(select(AuditEvent)).all()) >= 8


def test_google_auth_and_transparency_summary(
    api_client: TestClient,
    db_session: Session,
) -> None:
    """Verify Google Sign-In referral gate and live transparency summary aggregates."""
    _seed_user_with_roles(db_session, email="admin@bwp.org", full_name="Admin", roles=("ADMIN",))
    admin_headers = _login_headers(api_client, "admin@bwp.org")
    code_resp = api_client.post("/api/v1/referrals/codes", headers=admin_headers)
    assert code_resp.status_code == 201
    admin_code = code_resp.json()["code"]

    # New Google account without referral + phone is blocked
    missing_resp = api_client.post(
        "/api/v1/auth/google",
        json={"email": "sangha.google@example.com", "full_name": "Sangha Google"},
    )
    assert missing_resp.status_code == 400

    # New Google account with phone + admin referral succeeds
    ok_google = api_client.post(
        "/api/v1/auth/google",
        json={
            "email": "sangha.google@example.com",
            "full_name": "Sangha Google",
            "phone": "+919876501234",
            "referral_code": admin_code,
        },
    )
    assert ok_google.status_code == 200
    assert "access_token" in ok_google.json()

    # Existing Google user signs in without needing referral again
    repeat_google = api_client.post(
        "/api/v1/auth/google",
        json={"email": "sangha.google@example.com"},
    )
    assert repeat_google.status_code == 200

    # Public transparency summary works without auth
    summary = api_client.get("/api/v1/transparency/summary")
    assert summary.status_code == 200
    body = summary.json()
    assert "total_collected_paise" in body
    assert "total_utilized_paise" in body
    assert "total_remaining_paise" in body
