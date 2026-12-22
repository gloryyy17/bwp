"""Tests for Admin Organizations registration, listing, and encrypted documents."""

import secrets
from io import BytesIO

from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.kyc import get_kyc_storage
from app.core.config import get_settings
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models.access import Role, UserRole
from app.models.audit import AuditEvent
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
                "country": "India",
                "pan_number": "aabcs1429b",
            },
        )
        assert create_resp.status_code == 201
        org = create_resp.json()
        org_id = org["id"]
        assert org["email"] == "trust@sangha.org"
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
        list_resp = api_client.get(
            "/api/v1/admin/organizations?search=Sangha",
            headers=admin_headers,
        )
        assert list_resp.status_code == 200
        list_data = list_resp.json()
        assert list_data["total"] == 1
        kinds = {d["document_kind"] for d in list_data["items"][0]["documents"]}
        assert kinds == {"CERTIFICATE", "LOGO", "PAN_CARD"}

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
