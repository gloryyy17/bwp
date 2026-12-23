"""End-to-end integration tests for M1+ Auth, Referrals, KYC, Causes, Payments, Ledger & Audit."""

import base64
import json
import sys
import uuid
from io import BytesIO
from pathlib import Path

import httpx
import pytest
import scripts.create_admin as create_admin
from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas
from sqlalchemy import Select, event, func, select
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import ORMExecuteState, Session

from app.api.v1.kyc import get_kyc_storage
from app.core.config import Settings, get_settings
from app.core.security import compute_webhook_signature, hash_password
from app.main import app
from app.models.access import OTPPurpose, Role, UserRole
from app.models.audit import AuditEvent
from app.models.kyc import KYCDocument, KYCDocumentType, KYCSubmission
from app.models.ledger import LedgerEntry
from app.models.user import AccountStatus, KYCStatus, User
from app.services.admin_bootstrap import create_initial_super_admin
from app.services.kyc_storage import KYCObjectStorage
from tests.test_kyc_storage import _MemorySupabaseTransport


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
    reg_resp = api_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Ananda Donor",
            "email": "Ananda@Example.com",
            "phone": "+919876543210",
            "password": "StrongPassword123!",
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
            "password": "StrongPassword123!",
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

    profile_resp = api_client.patch(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens_1['access_token']}"},
        json={"full_name": "Ananda Updated", "phone": "+919876543211"},
    )
    assert profile_resp.status_code == 200
    assert profile_resp.json()["full_name"] == "Ananda Updated"
    assert profile_resp.json()["phone"] == "+919876543211"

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

    _seed_user_with_roles(db_session, email="admin@bwp.org", full_name="Admin", roles=("ADMIN",))
    admin_headers = _login_headers(api_client, "admin@bwp.org")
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
        db_session, email="referrer@bwp.org", full_name="Referrer", roles=("DONOR",)
    )
    _seed_user_with_roles(db_session, email="donor@bwp.org", full_name="Donor", roles=("DONOR",))
    _seed_user_with_roles(
        db_session,
        email="reviewer@bwp.org",
        full_name="Reviewer",
        roles=("KYC_REVIEWER",),
    )
    _seed_user_with_roles(
        db_session,
        email="super-admin@bwp.org",
        full_name="Super Admin",
        roles=("SUPER_ADMIN",),
    )
    _seed_user_with_roles(
        db_session,
        email="admin@bwp.org",
        full_name="Admin",
        roles=("ADMIN",),
    )

    ref_headers = _login_headers(api_client, "referrer@bwp.org")
    donor_headers = _login_headers(api_client, "donor@bwp.org")
    reviewer_headers = _login_headers(api_client, "reviewer@bwp.org")
    admin_headers = _login_headers(api_client, "admin@bwp.org")
    rev_headers = _login_headers(api_client, "super-admin@bwp.org")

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

    # Legacy metadata-only endpoint must not create incomplete SUBMITTED rows.
    legacy_resp = api_client.post(
        "/api/v1/kyc/submissions",
        json={"document_type": "PAN", "document_reference": "kyc-vault/donor/pan-v1.enc"},
        headers=donor_headers,
    )
    assert legacy_resp.status_code == 410
    assert "/api/v1/kyc/submissions/upload" in legacy_resp.json()["error"]["message"]

    storage = KYCObjectStorage(
        supabase_url="https://scwaolrnqowcuzjnebdt.supabase.co",
        secret_key="sb_secret_synthetic-test-key",
        encryption_key=b"\x33" * 32,
        transport=_MemorySupabaseTransport(),
    )
    pdf_buf = BytesIO()
    pdf_canvas = canvas.Canvas(pdf_buf)
    pdf_canvas.drawString(72, 720, "Synthetic Workflow KYC Document")
    pdf_canvas.save()
    synthetic_pdf = pdf_buf.getvalue()

    app.dependency_overrides[get_kyc_storage] = lambda: storage
    try:
        # KYC submission + correction + resubmission + approval
        sub_1 = api_client.post(
            "/api/v1/kyc/submissions/upload?document_type=PAN",
            content=synthetic_pdf,
            headers={**donor_headers, "Content-Type": "application/pdf"},
        )
        assert sub_1.status_code == 201
        sub_1_id = sub_1.json()["id"]

        # Duplicate active submission rejected
        sub_dup = api_client.post(
            "/api/v1/kyc/submissions/upload?document_type=PAN",
            content=synthetic_pdf,
            headers={**donor_headers, "Content-Type": "application/pdf"},
        )
        assert sub_dup.status_code == 409

        assert api_client.get("/api/v1/kyc/queue", headers=reviewer_headers).status_code == 403
        assert api_client.get("/api/v1/kyc/queue", headers=admin_headers).status_code == 403

        queue = api_client.get("/api/v1/kyc/queue", headers=rev_headers)
        assert queue.status_code == 200
        assert len(queue.json()) == 1
        assert queue.json()[0]["user_email"] == "donor@bwp.org"

        reviewer_decision = api_client.post(
            f"/api/v1/kyc/submissions/{sub_1_id}/review",
            json={"action": "APPROVE", "remarks": "Not authorized"},
            headers=reviewer_headers,
        )
        assert reviewer_decision.status_code == 403

        review_detail = api_client.get(
            f"/api/v1/kyc/submissions/{sub_1_id}",
            headers=rev_headers,
        )
        assert review_detail.status_code == 200
        assert review_detail.json()["document_reference"] != "LEGACY_REFERENCE_REDACTED"
        assert review_detail.json()["user_full_name"] == "Donor"

        corr = api_client.post(
            f"/api/v1/kyc/submissions/{sub_1_id}/review",
            json={"action": "REQUEST_CORRECTION", "remarks": "Image cropped"},
            headers=rev_headers,
        )
        assert corr.status_code == 200
        assert corr.json()["submission"]["status"] == "CORRECTION_REQUIRED"

        sub_2 = api_client.post(
            "/api/v1/kyc/submissions/upload?document_type=PAN",
            content=synthetic_pdf,
            headers={**donor_headers, "Content-Type": "application/pdf"},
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
    finally:
        app.dependency_overrides.pop(get_kyc_storage, None)
        storage.close()


def test_legacy_kyc_approval_is_rejected_after_locking_submission(
    api_client: TestClient,
    db_session: Session,
) -> None:
    """Unverified historical legacy rows cannot be approved, even after locking the row."""
    applicant = _seed_user_with_roles(
        db_session, email="lock-applicant@bwp.org", full_name="Applicant", roles=("DONOR",)
    )
    _seed_user_with_roles(
        db_session,
        email="lock-reviewer@bwp.org",
        full_name="Reviewer",
        roles=("SUPER_ADMIN",),
    )
    reviewer_headers = _login_headers(api_client, "lock-reviewer@bwp.org")

    legacy_submission = KYCSubmission(
        user_id=applicant.id,
        document_type=KYCDocumentType.PAN,
        document_reference="opaque-reference-1",
        status=KYCStatus.SUBMITTED,
    )
    applicant.kyc_status = KYCStatus.SUBMITTED
    db_session.add(legacy_submission)
    db_session.commit()
    db_session.refresh(legacy_submission)
    submission_id = str(legacy_submission.id)

    locked_queries: list[str] = []

    def capture_kyc_select(execute_state: ORMExecuteState) -> None:
        statement = execute_state.statement
        if not isinstance(statement, Select):
            return
        descriptions = statement.column_descriptions
        if any(description.get("entity") is KYCSubmission for description in descriptions):
            locked_queries.append(str(statement.compile(dialect=postgresql.dialect())))

    event.listen(db_session, "do_orm_execute", capture_kyc_select)
    try:
        response = api_client.post(
            f"/api/v1/kyc/submissions/{submission_id}/review",
            json={"action": "APPROVE"},
            headers=reviewer_headers,
        )
    finally:
        event.remove(db_session, "do_orm_execute", capture_kyc_select)

    assert response.status_code == 409
    assert response.json()["error"]["message"] == (
        "A securely stored KYC document is required for approval."
    )
    assert any("FOR UPDATE" in query for query in locked_queries)


def test_secure_kyc_upload_and_super_admin_document_download(
    api_client: TestClient,
    db_session: Session,
    tmp_path: Path,
) -> None:
    """Upload requires authentication and document download requires SUPER_ADMIN."""
    _seed_user_with_roles(
        db_session, email="secure-applicant@bwp.org", full_name="Applicant", roles=("DONOR",)
    )
    _seed_user_with_roles(
        db_session,
        email="secure-admin@bwp.org",
        full_name="Admin",
        roles=("ADMIN",),
    )
    _seed_user_with_roles(
        db_session,
        email="secure-super-admin@bwp.org",
        full_name="Super Admin",
        roles=("SUPER_ADMIN",),
    )
    applicant_headers = _login_headers(api_client, "secure-applicant@bwp.org")
    admin_headers = _login_headers(api_client, "secure-admin@bwp.org")
    super_admin_headers = _login_headers(api_client, "secure-super-admin@bwp.org")
    pdf_buffer = BytesIO()
    pdf = canvas.Canvas(pdf_buffer)
    pdf.drawString(72, 720, "Synthetic BWP KYC Test Document")
    pdf.showPage()
    pdf.save()
    pdf_path = tmp_path / "BWP_TEST_KYC.pdf"
    pdf_path.write_bytes(pdf_buffer.getvalue())
    document_bytes = pdf_path.read_bytes()

    class MemorySupabase(httpx.BaseTransport):
        def __init__(self) -> None:
            self.objects: dict[str, bytes] = {}

        def handle_request(self, request: httpx.Request) -> httpx.Response:
            object_prefix = "/storage/v1/object/kyc-documents/"
            if request.url.path.startswith(object_prefix):
                object_key = request.url.path[len(object_prefix) :]
                if request.method == "POST":
                    self.objects[object_key] = request.content
                    return httpx.Response(200, request=request)
                if request.method == "GET" and object_key in self.objects:
                    return httpx.Response(200, content=self.objects[object_key], request=request)
                if request.method == "GET":
                    return httpx.Response(404, request=request)
            if (
                request.url.path == "/storage/v1/object/kyc-documents"
                and request.method == "DELETE"
            ):
                for object_key in json.loads(request.content)["prefixes"]:
                    self.objects.pop(object_key, None)
                return httpx.Response(200, request=request)
            return httpx.Response(404, request=request)

    supabase = MemorySupabase()
    storage = KYCObjectStorage(
        supabase_url="https://scwaolrnqowcuzjnebdt.supabase.co",
        secret_key="sb_secret_synthetic-test-key",
        encryption_key=b"\x11" * 32,
        transport=supabase,
    )
    app.dependency_overrides[get_kyc_storage] = lambda: storage
    try:
        unauthenticated = api_client.post(
            "/api/v1/kyc/submissions/upload?document_type=PAN",
            content=document_bytes,
            headers={"Content-Type": "application/pdf"},
        )
        assert unauthenticated.status_code == 401

        upload = api_client.post(
            "/api/v1/kyc/submissions/upload",
            data={"document_type": "PAN"},
            files={"file": ("BWP_TEST_KYC.pdf", document_bytes, "application/pdf")},
            headers=applicant_headers,
        )
        assert upload.status_code == 201
        submission_id = upload.json()["id"]
        document_reference = upload.json()["document_reference"]
        assert len(document_reference) == 36
        assert all(object_key not in str(upload.json()) for object_key in supabase.objects)
        stored_ciphertext = next(iter(supabase.objects.values()))
        assert stored_ciphertext != document_bytes
        assert document_bytes not in stored_ciphertext

        status_response = api_client.get(
            "/api/v1/kyc/status",
            headers=applicant_headers,
        )
        assert status_response.status_code == 200
        assert status_response.json()["submissions"][0]["id"] == submission_id

        denied = api_client.get(
            f"/api/v1/kyc/submissions/{submission_id}/document",
            headers=admin_headers,
        )
        assert denied.status_code == 403
        assert db_session.scalar(
            select(AuditEvent).where(AuditEvent.action == "KYC_DOCUMENT_ACCESS_DENIED")
        )

        downloaded = api_client.get(
            f"/api/v1/kyc/submissions/{submission_id}/document",
            headers=super_admin_headers,
        )
        assert downloaded.status_code == 200
        assert downloaded.content == document_bytes
        assert downloaded.headers["cache-control"] == "private, no-store, max-age=0"
        assert downloaded.headers["x-content-type-options"] == "nosniff"
        assert db_session.scalar(
            select(AuditEvent).where(AuditEvent.action == "KYC_DOCUMENT_ACCESSED")
        )

        approved = api_client.post(
            f"/api/v1/kyc/submissions/{submission_id}/review",
            json={"action": "APPROVE", "remarks": "Synthetic document verified"},
            headers=super_admin_headers,
        )
        assert approved.status_code == 200
        assert approved.json()["submission"]["status"] == "APPROVED"
        updated_status = api_client.get("/api/v1/kyc/status", headers=applicant_headers)
        assert updated_status.status_code == 200
        assert updated_status.json()["kyc_status"] == "APPROVED"

        rejected_applicant = _seed_user_with_roles(
            db_session,
            email="secure-rejected-applicant@bwp.org",
            full_name="Rejected Applicant",
            roles=("DONOR",),
        )
        rejected_headers = _login_headers(api_client, rejected_applicant.email)
        rejected_upload = api_client.post(
            "/api/v1/kyc/submissions/upload",
            data={"document_type": "PAN"},
            files={"file": ("BWP_TEST_KYC.pdf", document_bytes, "application/pdf")},
            headers=rejected_headers,
        )
        assert rejected_upload.status_code == 201
        rejected_submission_id = rejected_upload.json()["id"]
        rejected = api_client.post(
            f"/api/v1/kyc/submissions/{rejected_submission_id}/review",
            json={"action": "REJECT", "remarks": "Synthetic test rejection"},
            headers=super_admin_headers,
        )
        assert rejected.status_code == 200
        assert rejected.json()["submission"]["status"] == "REJECTED"
        rejected_status = api_client.get("/api/v1/kyc/status", headers=rejected_headers)
        assert rejected_status.status_code == 200
        assert rejected_status.json()["kyc_status"] == "REJECTED"
    finally:
        app.dependency_overrides.pop(get_kyc_storage, None)
        storage.close()


def test_kyc_storage_failure_returns_503_and_rolls_back_retries(
    api_client: TestClient,
    db_session: Session,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Failed storage retries return a generic error and leave no partial KYC records."""
    applicant = _seed_user_with_roles(
        db_session,
        email="storage-failure-applicant@bwp.org",
        full_name="Storage Failure Applicant",
        roles=("DONOR",),
    )
    applicant_headers = _login_headers(api_client, "storage-failure-applicant@bwp.org")

    pdf_buffer = BytesIO()
    pdf = canvas.Canvas(pdf_buffer)
    pdf.drawString(72, 720, "Synthetic BWP KYC Storage Failure Test")
    pdf.showPage()
    pdf.save()
    document_bytes = pdf_buffer.getvalue()

    transport = _MemorySupabaseTransport()
    transport.fail_upload = True
    test_secret_key = "sb_secret_synthetic-storage-failure-key"
    test_encryption_key = bytes(range(32))
    storage = KYCObjectStorage(
        supabase_url="https://synthetic-project.supabase.co",
        secret_key=test_secret_key,
        encryption_key=test_encryption_key,
        transport=transport,
    )
    app.dependency_overrides[get_kyc_storage] = lambda: storage

    def assert_no_partial_submission() -> None:
        assert db_session.scalar(select(func.count()).select_from(KYCSubmission)) == 0
        assert db_session.scalar(select(func.count()).select_from(KYCDocument)) == 0
        db_session.refresh(applicant)
        assert applicant.kyc_status == KYCStatus.PENDING

    try:
        with caplog.at_level("DEBUG"):
            for _ in range(2):
                response = api_client.post(
                    "/api/v1/kyc/submissions/upload?document_type=PAN",
                    content=document_bytes,
                    headers={
                        **applicant_headers,
                        "Content-Type": "application/pdf",
                    },
                )

                assert response.status_code == 503
                assert response.json() == {
                    "error": {
                        "code": "HTTP_503",
                        "message": "KYC document storage is unavailable.",
                    }
                }
                assert test_secret_key not in response.text
                assert document_bytes.decode("latin-1") not in response.text
                assert_no_partial_submission()

        assert len(transport.requests) == 2
        assert transport.objects == {}
        assert test_secret_key not in caplog.text
        assert document_bytes.decode("latin-1") not in caplog.text
        assert test_encryption_key.hex() not in caplog.text
        assert base64.b64encode(test_encryption_key).decode("ascii") not in caplog.text
    finally:
        app.dependency_overrides.pop(get_kyc_storage, None)
        storage.close()


def test_production_rejects_http_and_sets_hsts_for_https(
    api_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Require HTTPS and emit HSTS when production is behind a TLS-terminating proxy."""
    monkeypatch.setattr("app.main.is_production", True)

    insecure = api_client.get("/health")
    assert insecure.status_code == 400
    assert insecure.json()["error"]["code"] == "HTTPS_REQUIRED"

    secure = api_client.get("https://testserver/health")
    assert secure.status_code == 200
    assert secure.headers["strict-transport-security"] == "max-age=31536000"


def test_admin_dashboard_lists_users_and_referrals(
    api_client: TestClient,
    db_session: Session,
) -> None:
    """Verify dashboard aggregation and admin list response contracts."""
    _seed_user_with_roles(
        db_session,
        email="dashboard-admin@bwp.org",
        full_name="Admin",
        roles=("ADMIN",),
    )
    _seed_user_with_roles(
        db_session,
        email="dashboard-donor@bwp.org",
        full_name="Donor",
        roles=("DONOR",),
    )
    _seed_user_with_roles(
        db_session,
        email="dashboard-applicant@bwp.org",
        full_name="Applicant",
        roles=("DONOR",),
        kyc_status=KYCStatus.SUBMITTED,
    )
    admin_headers = _login_headers(api_client, "dashboard-admin@bwp.org")
    donor_headers = _login_headers(api_client, "dashboard-donor@bwp.org")

    cause = api_client.post(
        "/api/v1/causes",
        json={
            "title": "Community Meals",
            "description": "Provide daily meals for local families in need.",
            "category": "food",
            "min_allocation_paise": 100,
        },
        headers=admin_headers,
    )
    assert cause.status_code == 201

    referral = api_client.post("/api/v1/referrals/codes", headers=donor_headers)
    assert referral.status_code == 201

    overview = api_client.get("/api/v1/admin/overview", headers=admin_headers)
    assert overview.status_code == 200
    assert overview.json()["total_users"] == 3
    assert overview.json()["pending_kyc_count"] == 1
    assert overview.json()["active_causes_count"] == 1
    assert overview.json()["total_donated_paise"] == 0
    statistics = api_client.get("/api/v1/admin/statistics?months=6", headers=admin_headers)
    assert statistics.status_code == 200
    assert len(statistics.json()["months"]) == 6
    assert all(month["net_donations_paise"] == 0 for month in statistics.json()["months"])

    users = api_client.get("/api/v1/admin/users", headers=admin_headers)
    assert users.status_code == 200
    assert users.json()["total"] == 3
    assert any(user["email"] == "dashboard-admin@bwp.org" for user in users.json()["items"])

    referrals = api_client.get("/api/v1/admin/referrals", headers=admin_headers)
    assert referrals.status_code == 200
    assert referrals.json()["total"] == 1
    assert referrals.json()["items"][0]["owner_email"] == "dashboard-donor@bwp.org"
    assert referrals.json()["items"][0]["code"] == referral.json()["code"]

    forbidden = api_client.get("/api/v1/admin/users", headers=donor_headers)
    assert forbidden.status_code == 403


def test_initial_super_admin_bootstrap_is_one_time(db_session: Session) -> None:
    """Allow a secure first-admin bootstrap but reject subsequent bootstrap attempts."""
    admin = create_initial_super_admin(
        db_session,
        full_name="Initial Admin",
        email="initial-admin@bwp.org",
        password="StrongPassword123!",
    )
    assert admin.email == "initial-admin@bwp.org"

    with pytest.raises(RuntimeError, match="SUPER_ADMIN account already exists"):
        create_initial_super_admin(
            db_session,
            full_name="Second Admin",
            email="second-admin@bwp.org",
            password="StrongPassword123!",
        )


def test_production_admin_bootstrap_requires_explicit_confirmation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Production bootstrap requires an explicit command-line opt-in."""
    monkeypatch.setattr(
        create_admin,
        "settings",
        Settings(
            ENVIRONMENT="production",
            DATABASE_URL="postgresql+psycopg://u:p@localhost:5432/prod",
            SECRET_KEY="a" * 40,
            PAYMENT_WEBHOOK_SECRET=None,
            ALLOWED_ORIGINS="https://admin.bwp.example.org",
            MOCK_MODE=False,
        ),
    )
    monkeypatch.setattr(sys, "argv", ["create_admin.py"])

    with pytest.raises(SystemExit, match="--confirm-production"):
        create_admin.main()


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
    _seed_user_with_roles(
        db_session,
        email="super-admin-finance@bwp.org",
        full_name="Super Admin",
        roles=("SUPER_ADMIN",),
        kyc_status=KYCStatus.APPROVED,
    )

    org_headers = _login_headers(api_client, "org@bwp.org")
    unverified_headers = _login_headers(api_client, "unverified@bwp.org")
    donor_headers = _login_headers(api_client, "verified@bwp.org")
    admin_headers = _login_headers(api_client, "finance@bwp.org")
    super_admin_headers = _login_headers(api_client, "super-admin-finance@bwp.org")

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

    unauthorized_verify = api_client.post(
        f"/api/v1/causes/utilization-reports/{report_id}/verify",
        json={"status": "VERIFIED"},
        headers=admin_headers,
    )
    assert unauthorized_verify.status_code == 403

    verify_rep = api_client.post(
        f"/api/v1/causes/utilization-reports/{report_id}/verify",
        json={"status": "VERIFIED"},
        headers=super_admin_headers,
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

    pending_certificate = api_client.get(
        f"/api/v1/payments/attempts/{attempt_id}/certificate.pdf",
        headers=donor_headers,
    )
    assert pending_certificate.status_code == 409
    pending_receipt = api_client.get(
        f"/api/v1/payments/attempts/{attempt_id}/receipt.pdf",
        headers=donor_headers,
    )
    assert pending_receipt.status_code == 409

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

    verified_overview = api_client.get("/api/v1/admin/overview", headers=admin_headers)
    assert verified_overview.status_code == 200
    assert verified_overview.json()["total_donated_paise"] == 50000
    verified_statistics = api_client.get("/api/v1/admin/statistics", headers=admin_headers)
    assert verified_statistics.status_code == 200
    assert (
        sum(month["net_donations_paise"] for month in verified_statistics.json()["months"]) == 50000
    )
    assert (
        sum(month["utilization_paise"] for month in verified_statistics.json()["months"]) == 50000
    )

    certificate = api_client.get(
        f"/api/v1/payments/attempts/{attempt_id}/certificate.pdf",
        headers=donor_headers,
    )
    assert certificate.status_code == 200
    assert certificate.headers["content-type"] == "application/pdf"
    assert certificate.content.startswith(b"%PDF-")
    assert "attachment" in certificate.headers["content-disposition"]

    receipt = api_client.get(
        f"/api/v1/payments/attempts/{attempt_id}/receipt.pdf",
        headers=donor_headers,
    )
    assert receipt.status_code == 200
    assert receipt.headers["content-type"] == "application/pdf"
    assert receipt.content.startswith(b"%PDF-")
    assert "donation-receipt" in receipt.headers["content-disposition"]

    foreign_certificate = api_client.get(
        f"/api/v1/payments/attempts/{attempt_id}/certificate.pdf",
        headers=unverified_headers,
    )
    assert foreign_certificate.status_code == 404
    foreign_receipt = api_client.get(
        f"/api/v1/payments/attempts/{attempt_id}/receipt.pdf",
        headers=unverified_headers,
    )
    assert foreign_receipt.status_code == 404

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

    refunded_certificate = api_client.get(
        f"/api/v1/payments/attempts/{attempt_id}/certificate.pdf",
        headers=donor_headers,
    )
    assert refunded_certificate.status_code == 409
    refunded_receipt = api_client.get(
        f"/api/v1/payments/attempts/{attempt_id}/receipt.pdf",
        headers=donor_headers,
    )
    assert refunded_receipt.status_code == 409
    refunded_overview = api_client.get("/api/v1/admin/overview", headers=admin_headers)
    assert refunded_overview.status_code == 200
    assert refunded_overview.json()["total_donated_paise"] == 0
    refunded_statistics = api_client.get("/api/v1/admin/statistics", headers=admin_headers)
    assert refunded_statistics.status_code == 200
    assert sum(month["donations_paise"] for month in refunded_statistics.json()["months"]) == 50000
    assert sum(month["refunds_paise"] for month in refunded_statistics.json()["months"]) == 50000
    assert sum(month["net_donations_paise"] for month in refunded_statistics.json()["months"]) == 0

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


def test_admin_causes_content_funds_and_image_upload(
    api_client: TestClient,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Verify admin cause content, image, audited funds, and localization workflows."""
    _seed_user_with_roles(
        db_session,
        email="cause-admin@bwp.org",
        full_name="Cause Admin",
        roles=("SUPER_ADMIN",),
    )
    headers = _login_headers(api_client, "cause-admin@bwp.org")
    monkeypatch.setattr("app.services.media_storage.MEDIA_UPLOAD_DIR", tmp_path)

    image_content = b"\x89PNG\r\n\x1a\n" + b"\x00" * 8
    unauthorized_upload = api_client.post(
        "/api/v1/media/upload",
        files={"file": ("cause.png", image_content, "image/png")},
    )
    assert unauthorized_upload.status_code == 401

    upload = api_client.post(
        "/api/v1/media/upload",
        headers=headers,
        files={"file": ("cause.png", image_content, "image/png")},
    )
    assert upload.status_code == 201
    image_url = upload.json()["url"]
    image_response = api_client.get(image_url)
    assert image_response.status_code == 200
    assert image_response.content == image_content

    invalid_upload = api_client.post(
        "/api/v1/media/upload",
        headers=headers,
        files={"file": ("cause.png", b"not an image", "image/png")},
    )
    assert invalid_upload.status_code == 422

    created = api_client.post(
        "/api/v1/causes",
        headers=headers,
        json={
            "title": "Community Meals",
            "description": "Meals for families in the local community.",
            "category": "food",
            "goal_paise": 250000,
            "image_url": image_url,
        },
    )
    assert created.status_code == 201
    cause = created.json()
    cause_id = cause["id"]
    assert cause["goal_paise"] == 250000
    assert cause["image_url"] == image_url
    assert cause["translations"][0]["locale"] == "en"

    translated = api_client.put(
        f"/api/v1/causes/{cause_id}/translations",
        headers=headers,
        json={
            "translations": [
                {
                    "locale": "mr",
                    "title": "समुदाय भोजन",
                    "description": "स्थानिक कुटुंबांसाठी जेवण.",
                    "category_label": "अन्न",
                }
            ]
        },
    )
    assert translated.status_code == 200
    localized_list = api_client.get("/api/v1/causes?locale=mr")
    assert localized_list.status_code == 200
    assert localized_list.json()[0]["title"] == "समुदाय भोजन"

    impact = api_client.post(
        f"/api/v1/causes/{cause_id}/impact-examples",
        headers=headers,
        json={
            "locale": "en",
            "title": "A week of meals",
            "description": "Provides meals for one family for a week.",
            "amount_paise": 10000,
        },
    )
    assert impact.status_code == 201
    reviewed = api_client.post(
        f"/api/v1/causes/impact-examples/{impact.json()['id']}/review",
        headers=headers,
        json={"status": "APPROVED"},
    )
    assert reviewed.status_code == 200

    first_funds_update = api_client.post(
        f"/api/v1/admin/causes/{cause_id}/funds",
        headers=headers,
        json={
            "goal_paise": 250000,
            "target_collected_paise": 100000,
            "target_utilized_paise": 20000,
            "reason": "Record initial approved grant and expenditure.",
        },
    )
    assert first_funds_update.status_code == 200
    assert first_funds_update.json()["available_balance_paise"] == 80000

    corrected_funds_update = api_client.post(
        f"/api/v1/admin/causes/{cause_id}/funds",
        headers=headers,
        json={
            "goal_paise": 200000,
            "target_collected_paise": 60000,
            "target_utilized_paise": 10000,
            "reason": "Correct the grant and expenditure totals.",
        },
    )
    assert corrected_funds_update.status_code == 200
    assert corrected_funds_update.json() == {
        "cause_id": cause_id,
        "goal_paise": 200000,
        "total_collected_paise": 60000,
        "total_utilized_paise": 10000,
        "available_balance_paise": 50000,
    }

    cause_detail = api_client.get(f"/api/v1/causes/{cause_id}?locale=mr")
    assert cause_detail.status_code == 200
    assert cause_detail.json()["cause"]["approved_impact_examples"][0]["status"] == "APPROVED"
    assert cause_detail.json()["cause"]["total_collected_paise"] == 60000
    assert cause_detail.json()["cause"]["total_utilized_paise"] == 10000

    from app.models.donation import DonationAllocation, DonationIntent, DonationIntentStatus

    donor_user = db_session.scalar(select(User).where(User.email == "cause-admin@bwp.org"))
    assert donor_user is not None
    donor_intent = DonationIntent(
        user_id=donor_user.id,
        idempotency_key=f"verified-donor-{uuid.uuid4().hex}",
        amount_paise=5000,
        currency="INR",
        status=DonationIntentStatus.PAID,
    )
    db_session.add(donor_intent)
    db_session.flush()
    db_session.add(
        DonationAllocation(
            donation_intent_id=donor_intent.id,
            cause_id=uuid.UUID(cause_id),
            amount_paise=5000,
        )
    )
    db_session.commit()

    protected_reduction = api_client.post(
        f"/api/v1/admin/causes/{cause_id}/funds",
        headers=headers,
        json={
            "target_collected_paise": 4000,
            "target_utilized_paise": 0,
            "reason": "Attempt to reduce below verified donor funds.",
        },
    )
    assert protected_reduction.status_code == 409
    unchanged = api_client.get(f"/api/v1/causes/{cause_id}")
    assert unchanged.json()["cause"]["total_collected_paise"] == 65000
    assert unchanged.json()["cause"]["total_utilized_paise"] == 10000

    from app.models.ledger import LedgerEntryType

    ledger_types = {
        entry.entry_type.value for entry in db_session.scalars(select(LedgerEntry)).all()
    }
    assert LedgerEntryType.ADJUSTMENT.value in ledger_types
    assert LedgerEntryType.REVERSAL.value in ledger_types
    assert (
        db_session.scalar(
            select(func.count(AuditEvent.id)).where(AuditEvent.action == "CAUSE_FUNDS_UPDATED")
        )
        == 2
    )


def test_custom_referral_transparency_and_admin_donations_contracts(
    api_client: TestClient,
    db_session: Session,
) -> None:
    """Verify custom admin referral codes, public transparency summary, and admin donations."""
    _seed_user_with_roles(
        db_session,
        email="contract-admin@bwp.org",
        full_name="Contract Admin",
        roles=("SUPER_ADMIN",),
        kyc_status=KYCStatus.APPROVED,
    )
    _seed_user_with_roles(
        db_session,
        email="contract-donor@bwp.org",
        full_name="Contract Donor",
        roles=("DONOR",),
        kyc_status=KYCStatus.APPROVED,
    )
    admin_headers = _login_headers(api_client, "contract-admin@bwp.org")
    donor_headers = _login_headers(api_client, "contract-donor@bwp.org")

    # Donor cannot issue custom referral code; Admin can
    donor_custom = api_client.post(
        "/api/v1/referrals/codes",
        json={"custom_code": "BWP-DONOR99"},
        headers=donor_headers,
    )
    assert donor_custom.status_code == 403

    admin_custom = api_client.post(
        "/api/v1/referrals/codes",
        json={"custom_code": "bwp-sangha26"},
        headers=admin_headers,
    )
    assert admin_custom.status_code == 201
    assert admin_custom.json()["code"] == "BWP-SANGHA26"

    dup_custom = api_client.post(
        "/api/v1/referrals/codes",
        json={"custom_code": "BWP-SANGHA26"},
        headers=admin_headers,
    )
    assert dup_custom.status_code == 409

    # Create one active and one paused cause
    active_cause = api_client.post(
        "/api/v1/causes",
        json={
            "title": "Monastic Healthcare",
            "description": "Essential medicines and regular health checkups.",
            "category": "HEALTHCARE",
            "min_allocation_paise": 1000,
            "goal_paise": 100000,
        },
        headers=admin_headers,
    )
    assert active_cause.status_code == 201
    active_id = active_cause.json()["id"]

    paused_cause = api_client.post(
        "/api/v1/causes",
        json={
            "title": "Paused Education Drive",
            "description": "Temporarily paused community education initiative.",
            "category": "EDUCATION",
            "min_allocation_paise": 1000,
            "goal_paise": 100000,
        },
        headers=admin_headers,
    )
    assert paused_cause.status_code == 201
    paused_id = paused_cause.json()["id"]
    api_client.patch(
        f"/api/v1/causes/{paused_id}",
        json={"status": "PAUSED", "status_remarks": "Draft pause"},
        headers=admin_headers,
    )

    public_causes = api_client.get("/api/v1/causes?include_all=true")
    assert public_causes.status_code == 200
    assert [c["id"] for c in public_causes.json()] == [active_id]

    admin_causes = api_client.get("/api/v1/causes?include_all=true", headers=admin_headers)
    assert admin_causes.status_code == 200
    assert {c["id"] for c in admin_causes.json()} == {active_id, paused_id}

    # Paid donation + transparency summary + /admin/donations + search filters
    intent = api_client.post(
        "/api/v1/donations/intents",
        json={
            "idempotency_key": f"idem-{uuid.uuid4()}",
            "currency": "INR",
            "allocations": [{"cause_id": active_id, "amount_paise": 30000}],
        },
        headers=donor_headers,
    )
    assert intent.status_code == 201
    attempt = api_client.post(
        "/api/v1/payments/attempts",
        json={"donation_intent_id": intent.json()["id"], "provider": "MOCK"},
        headers=donor_headers,
    )
    assert attempt.status_code == 201
    wh_body = (
        f'{{"provider_order_id":"{attempt.json()["provider_order_id"]}",'
        f'"provider_payment_id":"pay_contract_1","event_status":"SUCCEEDED","amount_paise":30000}}'
    ).encode()
    wh_sig = compute_webhook_signature(
        wh_body, get_settings().PAYMENT_WEBHOOK_SECRET.get_secret_value()
    )
    wh_resp = api_client.post(
        "/api/v1/payments/webhooks/MOCK",
        content=wh_body,
        headers={"Content-Type": "application/json", "X-Webhook-Signature": wh_sig},
    )
    assert wh_resp.status_code == 200

    summary = api_client.get("/api/v1/transparency/summary")
    assert summary.status_code == 200
    assert summary.json()["total_collected_paise"] == 30000
    assert len(summary.json()["cause_breakdowns"]) == 1

    donations = api_client.get(
        "/api/v1/admin/donations?search=contract-donor", headers=admin_headers
    )
    assert donations.status_code == 200
    assert donations.json()["total"] == 1
    row = donations.json()["items"][0]
    assert row["donor_email"] == "contract-donor@bwp.org"
    assert row["verified_payment_id"] is not None
    assert row["allocations"][0]["cause_title"] == "Monastic Healthcare"

    users_search = api_client.get(
        "/api/v1/admin/users?search=contract-donor", headers=admin_headers
    )
    assert users_search.status_code == 200
    assert users_search.json()["total"] == 1

    ref_search = api_client.get("/api/v1/admin/referrals?search=SANGHA26", headers=admin_headers)
    assert ref_search.status_code == 200
    assert ref_search.json()["total"] == 1


def test_full_end_to_end_donor_referral_kyc_donation_and_admin_lifecycle(
    api_client: TestClient,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Exercise the complete E2E workflow across referral, register, KYC, donation, and audit."""
    from tests.test_kyc_storage import _MemorySupabaseTransport, _synthetic_pdf

    transport = _MemorySupabaseTransport()
    storage = KYCObjectStorage(
        supabase_url="https://scwaolrnqowcuzjnebdt.supabase.co",
        secret_key="sb_secret_synthetic-e2e-test-key",
        encryption_key=b"\x33" * 32,
        transport=transport,
    )
    app.dependency_overrides[get_kyc_storage] = lambda: storage
    monkeypatch.setattr("app.api.v1.kyc.get_kyc_storage", lambda: storage)

    try:
        _seed_user_with_roles(
            db_session,
            email="e2e-superadmin@bwp.org",
            full_name="E2E Super Admin",
            roles=("SUPER_ADMIN",),
            kyc_status=KYCStatus.APPROVED,
        )
        admin_headers = _login_headers(api_client, "e2e-superadmin@bwp.org")

        # 1. Admin creates cause and official referral code
        cause_resp = api_client.post(
            "/api/v1/causes",
            json={
                "title": "E2E Sangha Welfare Clinic",
                "description": "Medical aid and medicine distribution for rural communities.",
                "category": "HEALTHCARE",
                "min_allocation_paise": 5000,
                "goal_paise": 500000,
            },
            headers=admin_headers,
        )
        assert cause_resp.status_code == 201
        cause_id = cause_resp.json()["id"]

        ref_resp = api_client.post(
            "/api/v1/referrals/codes",
            json={"custom_code": "BWP-E2E2026"},
            headers=admin_headers,
        )
        assert ref_resp.status_code == 201

        # 2. Invalid referral code fails registration without leaving orphan user
        bad_reg = api_client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Invalid Referral Donor",
                "email": "bad-ref@bwp.org",
                "password": "StrongPassword123!",
                "referral_code": "DOES-NOT-EXIST",
            },
        )
        assert bad_reg.status_code == 404
        assert db_session.scalar(select(User).where(User.email == "bad-ref@bwp.org")) is None

        # 3. Valid registration with referral code + login
        reg_resp = api_client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "E2E Donor",
                "email": "e2e-donor@bwp.org",
                "phone": "+919800001122",
                "password": "StrongPassword123!",
                "referral_code": "BWP-E2E2026",
            },
        )
        assert reg_resp.status_code == 201

        login_resp = api_client.post(
            "/api/v1/auth/login",
            json={"email": "e2e-donor@bwp.org", "password": "StrongPassword123!"},
        )
        assert login_resp.status_code == 200
        donor_tokens = login_resp.json()
        donor_headers = {"Authorization": f"Bearer {donor_tokens['access_token']}"}

        # 4. Synthetic encrypted KYC upload & Super Admin review/download/approve
        pdf_bytes = _synthetic_pdf()
        upload_resp = api_client.post(
            "/api/v1/kyc/submissions/upload?document_type=PAN",
            content=pdf_bytes,
            headers={**donor_headers, "Content-Type": "application/pdf"},
        )
        assert upload_resp.status_code == 201
        submission_id = upload_resp.json()["id"]

        # Unauthenticated or non-super-admin download rejected
        assert (
            api_client.get(
                f"/api/v1/kyc/submissions/{submission_id}/document",
                headers=donor_headers,
            ).status_code
            == 403
        )

        doc_resp = api_client.get(
            f"/api/v1/kyc/submissions/{submission_id}/document",
            headers=admin_headers,
        )
        assert doc_resp.status_code == 200
        assert doc_resp.content == pdf_bytes

        approve_resp = api_client.post(
            f"/api/v1/kyc/submissions/{submission_id}/review",
            json={"action": "APPROVE", "remarks": "Synthetic E2E verified"},
            headers=admin_headers,
        )
        assert approve_resp.status_code == 200

        # 5. Donation intent -> PaymentAttempt -> Signed Webhook -> Receipt PDF -> Admin Views
        intent_resp = api_client.post(
            "/api/v1/donations/intents",
            json={
                "idempotency_key": f"e2e-idem-{uuid.uuid4()}",
                "currency": "INR",
                "allocations": [{"cause_id": cause_id, "amount_paise": 25000}],
            },
            headers=donor_headers,
        )
        assert intent_resp.status_code == 201

        attempt_resp = api_client.post(
            "/api/v1/payments/attempts",
            json={"donation_intent_id": intent_resp.json()["id"], "provider": "MOCK"},
            headers=donor_headers,
        )
        assert attempt_resp.status_code == 201
        attempt_id = attempt_resp.json()["id"]

        wh_body = (
            f'{{"provider_order_id":"{attempt_resp.json()["provider_order_id"]}",'
            f'"provider_payment_id":"pay_e2e_01","event_status":"SUCCEEDED","amount_paise":25000}}'
        ).encode()
        wh_sig = compute_webhook_signature(
            wh_body, get_settings().PAYMENT_WEBHOOK_SECRET.get_secret_value()
        )
        wh_resp = api_client.post(
            "/api/v1/payments/webhooks/MOCK",
            content=wh_body,
            headers={"Content-Type": "application/json", "X-Webhook-Signature": wh_sig},
        )
        assert wh_resp.status_code == 200
        assert wh_resp.json()["status"] == "SUCCEEDED"

        receipt_resp = api_client.get(
            f"/api/v1/payments/attempts/{attempt_id}/receipt.pdf",
            headers=donor_headers,
        )
        assert receipt_resp.status_code == 200
        assert receipt_resp.content.startswith(b"%PDF-")

        overview_resp = api_client.get("/api/v1/admin/overview", headers=admin_headers)
        assert overview_resp.status_code == 200
        assert overview_resp.json()["total_donated_paise"] == 25000

        # 6. Donor logout revokes refresh token
        logout_resp = api_client.post(
            "/api/v1/auth/logout",
            json={"refresh_token": donor_tokens["refresh_token"]},
            headers=donor_headers,
        )
        assert logout_resp.status_code == 200
        assert (
            api_client.post(
                "/api/v1/auth/refresh",
                json={"refresh_token": donor_tokens["refresh_token"]},
            ).status_code
            == 401
        )
    finally:
        app.dependency_overrides.pop(get_kyc_storage, None)
        storage.close()


def test_register_normalizes_blank_optional_phone_and_referral_code(
    api_client: TestClient,
) -> None:
    resp = api_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Optional Fields Donor",
            "email": "optional-donor@bwp.org",
            "phone": "   ",
            "password": "StrongPassword123!",
            "referral_code": "",
        },
    )
    assert resp.status_code == 201
    payload = resp.json()
    assert payload["phone"] is None
    assert payload["email"] == "optional-donor@bwp.org"
