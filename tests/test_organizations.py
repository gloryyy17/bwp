"""Tests for Admin Organizations registration, listing, and encrypted documents."""

import secrets
from io import BytesIO

from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.kyc import get_kyc_storage
from app.core.config import get_settings
from app.core.security import create_access_token, hash_password, verify_password
from app.main import app
from app.models.access import Role, UserRole
from app.models.audit import AuditEvent
from app.models.organization import Organization
from app.models.user import AccountStatus, KYCStatus, User
from app.services.kyc_storage import KYCObjectStorage
from tests.test_kyc_storage import _MemorySupabaseTransport


def _seed_user(db: Session, *, email: str, role_name: str) -> User:
    user = User(
        full_name=f"Synthetic {role_name}",
        email=email,
        password_hash=hash_password("StrongPassword123!"),
        kyc_status=KYCStatus.APPROVED,
        account_status=AccountStatus.ACTIVE,
    )
    db.add(user)
    db.flush()
    role = db.scalar(select(Role).where(Role.name == role_name))
    if role is None:
        role = Role(name=role_name, description=f"Role {role_name}")
        db.add(role)
        db.flush()
    db.add(UserRole(user_id=user.id, role_id=role.id))
    db.commit()
    db.refresh(user)
    return user


def _synthetic_pdf() -> bytes:
    buf = BytesIO()
    pdf = canvas.Canvas(buf)
    pdf.drawString(72, 720, "Synthetic Organization Registration Certificate")
    pdf.save()
    return buf.getvalue()


def test_organization_registration_documents_and_rbac(
    api_client: TestClient,
    db_session: Session,
) -> None:
    """Admin registers an organization with certificate, logo, and PAN card safely."""
    admin = _seed_user(db_session, email="org-admin@bwp.org", role_name="SUPER_ADMIN")
    donor = _seed_user(db_session, email="org-donor@bwp.org", role_name="DONOR")

    settings = get_settings()
    admin_token = create_access_token(
        user_id=admin.id,
        roles=["SUPER_ADMIN"],
        settings=settings,
    )
    donor_token = create_access_token(
        user_id=donor.id,
        roles=["DONOR"],
        settings=settings,
    )
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    donor_headers = {"Authorization": f"Bearer {donor_token}"}

    transport = _MemorySupabaseTransport()
    storage = KYCObjectStorage(
        supabase_url="https://scwaolrnqowcuzjnebdt.supabase.co",
        secret_key="sb_secret_synthetic-test-key",
        encryption_key=secrets.token_bytes(32),
        transport=transport,
    )
    app.dependency_overrides[get_kyc_storage] = lambda: storage

    try:
        # Donor is rejected with 403
        forbidden = api_client.get("/api/v1/admin/organizations", headers=donor_headers)
        assert forbidden.status_code == 403

        # Admin registers an organization
        create_resp = api_client.post(
            "/api/v1/admin/organizations",
            headers=admin_headers,
            json={
                "organization_name": "Sangha Seva Trust",
                "email": "Trust@Sangha.org",
                "phone": "+919800001111",
                "concerned_person": "Rahul Kamble",
                "address": "101 Dhamma Marg, Pune, Maharashtra",
                "city": "Pune",
                "state": "Maharashtra",
                "country": "India",
                "pan_number": "aabcs1429b",
            },
        )
        assert create_resp.status_code == 201
        org = create_resp.json()
        org_id = org["id"]
        assert org["email"] == "trust@sangha.org"
        assert org["city"] == "Pune"
        assert org["state"] == "Maharashtra"
        assert org["pan_number"] == "AABCS1429B"

        # Duplicate email returns 409
        dup_resp = api_client.post(
            "/api/v1/admin/organizations",
            headers=admin_headers,
            json={
                "organization_name": "Duplicate Org",
                "email": "trust@sangha.org",
                "phone": "+919800009999",
                "concerned_person": "Other Person",
                "address": "Another Address",
                "country": "India",
            },
        )
        assert dup_resp.status_code == 409

        # Upload Certificate (PDF), Logo (PNG), and PAN Card (JPEG)
        cert_bytes = _synthetic_pdf()
        logo_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 24
        pan_bytes = b"\xff\xd8\xff" + b"\x00" * 24

        cert_up = api_client.post(
            f"/api/v1/admin/organizations/{org_id}/documents/CERTIFICATE",
            headers=admin_headers,
            files={"file": ("cert.pdf", cert_bytes, "application/pdf")},
        )
        assert cert_up.status_code == 201

        # Logo rejects PDF
        bad_logo = api_client.post(
            f"/api/v1/admin/organizations/{org_id}/documents/LOGO",
            headers=admin_headers,
            files={"file": ("bad.pdf", cert_bytes, "application/pdf")},
        )
        assert bad_logo.status_code == 415

        logo_up = api_client.post(
            f"/api/v1/admin/organizations/{org_id}/documents/LOGO",
            headers=admin_headers,
            files={"file": ("logo.png", logo_bytes, "image/png")},
        )
        assert logo_up.status_code == 201

        pan_up = api_client.post(
            f"/api/v1/admin/organizations/{org_id}/documents/PAN_CARD",
            headers=admin_headers,
            files={"file": ("pan.jpg", pan_bytes, "image/jpeg")},
        )
        assert pan_up.status_code == 201

        # Stored objects in Supabase memory transport must be ciphertext, never plaintext
        assert all(
            blob not in (cert_bytes, logo_bytes, pan_bytes) for blob in transport.objects.values()
        )

        # List with search returns full details + all 3 document metadata entries
        for term in ("Sangha", "pune", "maharashtra"):
            list_resp = api_client.get(
                f"/api/v1/admin/organizations?search={term}",
                headers=admin_headers,
            )
            assert list_resp.status_code == 200
            list_data = list_resp.json()
            assert list_data["total"] == 1
        item = list_data["items"][0]
        assert item["city"] == "Pune"
        assert item["state"] == "Maharashtra"
        docs_by_kind = {d["document_kind"]: d for d in item["documents"]}
        assert set(docs_by_kind) == {"CERTIFICATE", "LOGO", "PAN_CARD"}
        assert docs_by_kind["CERTIFICATE"]["original_filename"] == "cert.pdf"
        assert docs_by_kind["CERTIFICATE"]["content_type"] == "application/pdf"
        assert docs_by_kind["CERTIFICATE"]["size_bytes"] == len(cert_bytes)
        assert docs_by_kind["LOGO"]["original_filename"] == "logo.png"
        assert docs_by_kind["LOGO"]["content_type"] == "image/png"
        assert docs_by_kind["PAN_CARD"]["original_filename"] == "pan.jpg"
        assert docs_by_kind["PAN_CARD"]["content_type"] == "image/jpeg"
        for doc_meta in docs_by_kind.values():
            assert doc_meta["created_at"]
            assert doc_meta["updated_at"]

        # Update city & state via PATCH
        patch_resp = api_client.patch(
            f"/api/v1/admin/organizations/{org_id}",
            headers=admin_headers,
            json={"city": "Mumbai", "state": "Maharashtra"},
        )
        assert patch_resp.status_code == 200
        assert patch_resp.json()["city"] == "Mumbai"

        # Download decrypted documents back verbatim
        for kind, expected_bytes in [
            ("CERTIFICATE", cert_bytes),
            ("LOGO", logo_bytes),
            ("PAN_CARD", pan_bytes),
        ]:
            dl = api_client.get(
                f"/api/v1/admin/organizations/{org_id}/documents/{kind}",
                headers=admin_headers,
            )
            assert dl.status_code == 200
            assert dl.headers["cache-control"] == "no-store"
            assert dl.content == expected_bytes

        # Audit events recorded
        actions = {
            e.action
            for e in db_session.scalars(select(AuditEvent)).all()
            if e.entity_type in {"organization", "organization_document"}
        }
        assert "ORGANIZATION_CREATED" in actions
        assert "ORGANIZATION_DOCUMENT_UPLOADED" in actions
        assert "ORGANIZATION_DOCUMENT_ACCESSED" in actions
    finally:
        app.dependency_overrides.pop(get_kyc_storage, None)
        storage.close()


def test_apk_organization_self_registration_and_admin_visibility(
    api_client: TestClient,
    db_session: Session,
) -> None:
    """APK registers an organization with hashed password & encrypted docs visible to Admin."""
    admin = _seed_user(db_session, email="apk-admin@bwp.org", role_name="ADMIN")
    donor = _seed_user(db_session, email="apk-donor@bwp.org", role_name="DONOR")

    settings = get_settings()
    admin_token = create_access_token(user_id=admin.id, roles=["ADMIN"], settings=settings)
    donor_token = create_access_token(user_id=donor.id, roles=["DONOR"], settings=settings)
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    donor_headers = {"Authorization": f"Bearer {donor_token}"}

    transport = _MemorySupabaseTransport()
    storage = KYCObjectStorage(
        supabase_url="https://scwaolrnqowcuzjnebdt.supabase.co",
        secret_key="sb_secret_synthetic-test-key",
        encryption_key=secrets.token_bytes(32),
        transport=transport,
    )
    app.dependency_overrides[get_kyc_storage] = lambda: storage

    raw_password = "OrgStrongPassword!42"
    cert_bytes = _synthetic_pdf()
    logo_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 24
    pan_bytes = b"\xff\xd8\xff" + b"\x00" * 24

    try:
        # Too-short password returns 422 and never echoes raw input
        weak_resp = api_client.post(
            "/api/v1/organizations/register",
            data={
                "organization_name": "Weak Org",
                "email": "weak@org.example",
                "phone": "+919822220000",
                "concerned_person": "Test Person",
                "password": "short",
                "address": "1 Main Street, Nagpur",
                "city": "Nagpur",
                "state": "Maharashtra",
                "country": "India",
            },
        )
        assert weak_resp.status_code == 422
        assert "short" not in weak_resp.text

        # Invalid logo type (PDF) fails with 415 without creating user or org
        bad_logo_resp = api_client.post(
            "/api/v1/organizations/register",
            data={
                "organization_name": "Bad Logo Org",
                "email": "badlogo@org.example",
                "phone": "+919822220001",
                "concerned_person": "Test Person",
                "password": raw_password,
                "address": "1 Main Street, Nagpur",
                "city": "Nagpur",
                "state": "Maharashtra",
                "country": "India",
            },
            files={"logo": ("logo.pdf", cert_bytes, "application/pdf")},
        )
        assert bad_logo_resp.status_code == 415
        bad_org = db_session.scalar(
            select(Organization).where(Organization.email == "badlogo@org.example")
        )
        assert bad_org is None
        assert db_session.scalar(select(User).where(User.email == "badlogo@org.example")) is None

        # Valid APK registration with all fields and 3 encrypted documents
        reg_resp = api_client.post(
            "/api/v1/organizations/register",
            data={
                "organization_name": "Karuna Welfare Society",
                "email": "APK@Karuna.org",
                "phone": "+919833334444",
                "concerned_person": "Meera Gaikwad",
                "password": raw_password,
                "address": "42 Deekshabhoomi Road",
                "city": "Nagpur",
                "state": "Maharashtra",
                "country": "India",
                "pan_number": "abctk1234z",
            },
            files={
                "certificate": ("reg-cert.pdf", cert_bytes, "application/pdf"),
                "logo": ("karuna-logo.png", logo_bytes, "image/png"),
                "pan_card": ("karuna-pan.jpg", pan_bytes, "image/jpeg"),
            },
        )
        assert reg_resp.status_code == 201
        assert raw_password not in reg_resp.text
        assert "password_hash" not in reg_resp.text

        created = reg_resp.json()
        assert created["status"] == "PENDING"
        assert created["review_remarks"] is None
        assert created["reviewed_by"] is None
        assert created["reviewed_by_name"] is None
        assert created["reviewed_at"] is None
        assert created["email"] == "apk@karuna.org"
        assert created["city"] == "Nagpur"
        assert created["state"] == "Maharashtra"
        assert created["pan_number"] == "ABCTK1234Z"
        assert created["owner_user_id"] is not None
        assert created["owner_user_id"] == created["created_by_user_id"]
        assert {d["document_kind"] for d in created["documents"]} == {
            "CERTIFICATE",
            "LOGO",
            "PAN_CARD",
        }

        # Owner user exists with bcrypt-hashed password and ORGANIZATION role
        owner = db_session.scalar(select(User).where(User.email == "apk@karuna.org"))
        assert owner is not None
        assert owner.password_hash != raw_password
        assert verify_password(raw_password, owner.password_hash)
        role_names = set(
            db_session.scalars(
                select(Role.name)
                .join(UserRole, UserRole.role_id == Role.id)
                .where(UserRole.user_id == owner.id)
            ).all()
        )
        assert "ORGANIZATION" in role_names

        # Owner can authenticate using email & password and inspect own pending status
        login_resp = api_client.post(
            "/api/v1/auth/login",
            json={"email": "apk@karuna.org", "password": raw_password},
        )
        assert login_resp.status_code == 200
        assert "access_token" in login_resp.json()
        owner_headers = {"Authorization": f"Bearer {login_resp.json()['access_token']}"}
        me_orgs = api_client.get("/api/v1/organizations/me", headers=owner_headers)
        assert me_orgs.status_code == 200
        assert me_orgs.json()["total"] == 1
        assert me_orgs.json()["items"][0]["status"] == "PENDING"

        # Duplicate email is rejected with 409
        dup_resp = api_client.post(
            "/api/v1/organizations/register",
            data={
                "organization_name": "Karuna Clone",
                "email": "apk@karuna.org",
                "phone": "+919833339999",
                "concerned_person": "Other Person",
                "password": raw_password,
                "address": "99 Other Road",
                "city": "Nagpur",
                "state": "Maharashtra",
                "country": "India",
            },
        )
        assert dup_resp.status_code == 409

        # Stored objects must be encrypted ciphertext
        assert all(
            blob not in (cert_bytes, logo_bytes, pan_bytes) for blob in transport.objects.values()
        )

        # Donor cannot access admin organizations endpoint or review endpoint
        donor_list = api_client.get("/api/v1/admin/organizations", headers=donor_headers)
        assert donor_list.status_code == 403
        donor_review = api_client.post(
            f"/api/v1/admin/organizations/{created['id']}/review",
            headers=donor_headers,
            json={"action": "APPROVE", "remarks": "Unauthorized"},
        )
        assert donor_review.status_code == 403

        # Admin sees the APK-registered org when searching by city
        admin_list = api_client.get(
            "/api/v1/admin/organizations?search=Nagpur&status=PENDING",
            headers=admin_headers,
        )
        assert admin_list.status_code == 200
        assert admin_list.json()["total"] == 1
        fetched = admin_list.json()["items"][0]
        assert fetched["organization_name"] == "Karuna Welfare Society"
        assert fetched["city"] == "Nagpur"
        assert fetched["state"] == "Maharashtra"
        assert fetched["status"] == "PENDING"
        assert fetched["owner_user_id"] == str(owner.id)
        assert len(fetched["documents"]) == 3

        # Reject/Suspend without non-blank remarks returns 422
        blank_reject = api_client.post(
            f"/api/v1/admin/organizations/{created['id']}/review",
            headers=admin_headers,
            json={"action": "REJECT", "remarks": "   "},
        )
        assert blank_reject.status_code == 422

        # Admin rejects with remarks; owner sees REJECTED + remarks on /organizations/me
        reject_resp = api_client.post(
            f"/api/v1/admin/organizations/{created['id']}/review",
            headers=admin_headers,
            json={"action": "REJECT", "remarks": "Certificate scan unreadable"},
        )
        assert reject_resp.status_code == 200
        rejected = reject_resp.json()
        assert rejected["status"] == "REJECTED"
        assert rejected["review_remarks"] == "Certificate scan unreadable"
        assert rejected["reviewed_by"] == str(admin.id)
        assert rejected["reviewed_by_name"] == admin.full_name
        assert rejected["reviewed_at"] is not None

        me_after_reject = api_client.get("/api/v1/organizations/me", headers=owner_headers)
        assert me_after_reject.status_code == 200
        assert me_after_reject.json()["items"][0]["status"] == "REJECTED"
        assert me_after_reject.json()["items"][0]["review_remarks"] == "Certificate scan unreadable"

        # Admin approves organization; duplicate approve returns 409
        approve_resp = api_client.post(
            f"/api/v1/admin/organizations/{created['id']}/review",
            headers=admin_headers,
            json={"action": "APPROVE", "remarks": "Trust deed and PAN verified"},
        )
        assert approve_resp.status_code == 200
        approved = approve_resp.json()
        assert approved["status"] == "APPROVED"
        assert approved["review_remarks"] == "Trust deed and PAN verified"
        assert approved["reviewed_by"] == str(admin.id)

        dup_approve = api_client.post(
            f"/api/v1/admin/organizations/{created['id']}/review",
            headers=admin_headers,
            json={"action": "APPROVE", "remarks": "Repeated"},
        )
        assert dup_approve.status_code == 409

        # Admin suspends approved organization with remarks
        suspend_resp = api_client.post(
            f"/api/v1/admin/organizations/{created['id']}/review",
            headers=admin_headers,
            json={"action": "SUSPEND", "remarks": "Annual compliance audit pending"},
        )
        assert suspend_resp.status_code == 200
        assert suspend_resp.json()["status"] == "SUSPENDED"

        filtered_suspended = api_client.get(
            "/api/v1/admin/organizations?status=SUSPENDED",
            headers=admin_headers,
        )
        assert filtered_suspended.status_code == 200
        assert filtered_suspended.json()["total"] == 1

        # Organization-only account must NOT appear in Donors & Accounts or Donor KYC
        users_list = api_client.get("/api/v1/admin/users", headers=admin_headers)
        assert users_list.status_code == 200
        listed_emails = {u["email"] for u in users_list.json()["items"]}
        assert "apk@karuna.org" not in listed_emails
        assert "apk-donor@bwp.org" in listed_emails

        org_kyc_attempt = api_client.post(
            "/api/v1/kyc/submissions/upload?document_type=PAN",
            headers=owner_headers,
            files={"file": ("cert.pdf", cert_bytes, "application/pdf")},
        )
        assert org_kyc_attempt.status_code == 403

        # Organization owner cannot review/approve their own organization even if granted ADMIN role
        admin_role = db_session.scalar(select(Role).where(Role.name == "ADMIN"))
        assert admin_role is not None
        db_session.add(UserRole(user_id=owner.id, role_id=admin_role.id))
        db_session.commit()
        owner_admin_token = create_access_token(
            user_id=owner.id,
            roles=["ADMIN", "ORGANIZATION"],
            settings=settings,
        )
        self_review = api_client.post(
            f"/api/v1/admin/organizations/{created['id']}/review",
            headers={"Authorization": f"Bearer {owner_admin_token}"},
            json={"action": "APPROVE", "remarks": "Self approval attempt"},
        )
        assert self_review.status_code == 403

        # Audit events recorded without logging raw password
        review_actions = {
            e.action
            for e in db_session.scalars(
                select(AuditEvent).where(AuditEvent.entity_type == "organization")
            ).all()
        }
        assert {
            "ORGANIZATION_REGISTERED",
            "ORGANIZATION_REVIEW_REJECT",
            "ORGANIZATION_REVIEW_APPROVE",
            "ORGANIZATION_REVIEW_SUSPEND",
        }.issubset(review_actions)

        reg_events = list(
            db_session.scalars(
                select(AuditEvent).where(AuditEvent.action == "ORGANIZATION_REGISTERED")
            ).all()
        )
        assert len(reg_events) == 1
        assert raw_password not in str(reg_events[0].new_values)

        # Archiving a donor hides them from /admin/users and blocks login
        donor.is_archived = True
        db_session.commit()
        users_after_archive = api_client.get("/api/v1/admin/users", headers=admin_headers)
        assert "apk-donor@bwp.org" not in {
            u["email"] for u in users_after_archive.json()["items"]
        }
        archived_login = api_client.post(
            "/api/v1/auth/login",
            json={"email": "apk-donor@bwp.org", "password": "StrongPassword123!"},
        )
        assert archived_login.status_code == 403

        # Public organizations endpoint returns only APPROVED/ACTIVE orgs without PII
        pub_before = api_client.get("/api/v1/organizations/public")
        assert pub_before.status_code == 200
        assert pub_before.json()["total"] == 0
        assert (
            api_client.get(f"/api/v1/organizations/public/{created['id']}/logo").status_code
            == 404
        )
    finally:
        app.dependency_overrides.pop(get_kyc_storage, None)
        storage.close()


def test_public_organizations_shows_only_approved_without_pii(
    api_client: TestClient,
    db_session: Session,
) -> None:
    """Public organizations API exposes approved/active organizations without PII."""
    admin = _seed_user(db_session, email="pub-admin@bwp.org", role_name="ADMIN")
    admin_token = create_access_token(
        user_id=admin.id, roles=["ADMIN"], settings=get_settings()
    )
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    transport = _MemorySupabaseTransport()
    storage = KYCObjectStorage(
        supabase_url="https://scwaolrnqowcuzjnebdt.supabase.co",
        secret_key="sb_secret_synthetic-test-key",
        encryption_key=secrets.token_bytes(32),
        transport=transport,
    )
    app.dependency_overrides[get_kyc_storage] = lambda: storage
    logo_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 24

    try:
        reg = api_client.post(
            "/api/v1/organizations/register",
            data={
                "organization_name": "Tars Technology",
                "email": "pub-tars@example.com",
                "phone": "+919865327419",
                "concerned_person": "Gayatri",
                "password": "StrongOrgPassword!99",
                "address": "Tars Technology Road",
                "city": "Nagpur",
                "state": "Maharashtra",
                "country": "India",
                "pan_number": "ABHE257J",
            },
            files={"logo": ("logo.png", logo_bytes, "image/png")},
        )
        assert reg.status_code == 201
        org_id = reg.json()["id"]

        assert api_client.get("/api/v1/organizations/public").json()["total"] == 0

        approve = api_client.post(
            f"/api/v1/admin/organizations/{org_id}/review",
            headers=admin_headers,
            json={"action": "APPROVE", "remarks": "Verified"},
        )
        assert approve.status_code == 200

        pub = api_client.get("/api/v1/organizations/public")
        assert pub.status_code == 200
        body = pub.json()
        assert body["total"] == 1
        item = body["items"][0]
        assert item["organization_name"] == "Tars Technology"
        assert item["city"] == "Nagpur"
        assert item["has_logo"] is True
        assert "email" not in item
        assert "phone" not in item
        assert "pan_number" not in item

        logo_res = api_client.get(f"/api/v1/organizations/public/{org_id}/logo")
        assert logo_res.status_code == 200
        assert logo_res.content == logo_bytes
    finally:
        app.dependency_overrides.pop(get_kyc_storage, None)
        storage.close()
