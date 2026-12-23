"""End-to-end KYC binary upload, encryption, cleanup, and review workflow tests."""

import uuid
from io import BytesIO
from unittest.mock import patch

from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas
from sqlalchemy import func, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.api.v1.kyc import get_kyc_storage
from app.core.config import get_settings
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models.access import Role, UserRole
from app.models.kyc import KYCDocument, KYCSubmission
from app.models.user import AccountStatus, KYCStatus, User
from app.services.kyc_storage import KYCObjectStorage
from tests.test_kyc_storage import _MemorySupabaseTransport


def _seed_user(db: Session, *, email: str, role_name: str) -> User:
    user = User(
        full_name=f"Synthetic {role_name}",
        email=email,
        password_hash=hash_password("StrongPassword123!"),
        kyc_status=KYCStatus.PENDING,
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


def _auth_headers(user: User, roles: list[str]) -> dict[str, str]:
    token = create_access_token(user_id=user.id, roles=roles, settings=get_settings())
    return {"Authorization": f"Bearer {token}"}


def _synthetic_pdf() -> bytes:
    buf = BytesIO()
    pdf = canvas.Canvas(buf)
    pdf.drawString(72, 720, "Synthetic E2E KYC Document")
    pdf.save()
    return buf.getvalue()


def test_kyc_raw_binary_uploads_pdf_jpeg_png_retry_and_admin_decryption(
    api_client: TestClient,
    db_session: Session,
) -> None:
    """Verify PDF, JPEG, PNG binary uploads matching Flutter postBytes, retries, and review."""
    super_admin = _seed_user(db_session, email="e2e-sa@bwp.org", role_name="SUPER_ADMIN")
    sa_headers = _auth_headers(super_admin, ["SUPER_ADMIN"])

    transport = _MemorySupabaseTransport()
    storage = KYCObjectStorage(
        supabase_url="https://scwaolrnqowcuzjnebdt.supabase.co",
        secret_key="sb_secret_synthetic-test-key",
        encryption_key=b"\x22" * 32,
        transport=transport,
    )
    app.dependency_overrides[get_kyc_storage] = lambda: storage

    samples = [
        ("pdf@bwp.org", "PAN", "application/pdf", _synthetic_pdf()),
        ("jpeg@bwp.org", "AADHAAR_MASKED", "image/jpeg", b"\xff\xd8\xff\xe0" + b"\x10" * 64),
        (
            "png@bwp.org",
            "VOTER_ID",
            "image/png",
            b"\x89PNG\r\n\x1a\n" + b"\x20" * 64,
        ),
    ]

    try:
        for email, doc_type, mime_type, payload_bytes in samples:
            donor = _seed_user(db_session, email=email, role_name="DONOR")
            donor_headers = _auth_headers(donor, ["DONOR"])

            # Invalid file rejection (plain text pretending to be PDF) leaves 0 rows/objects
            bad_resp = api_client.post(
                f"/api/v1/kyc/submissions/upload?document_type={doc_type}",
                content=b"not-a-valid-document",
                headers={**donor_headers, "Content-Type": mime_type},
            )
            assert bad_resp.status_code == 415

            # Oversized upload (> 10 MiB default limit) rejected with 413
            max_bytes = get_settings().KYC_MAX_FILE_SIZE_BYTES
            oversized_resp = api_client.post(
                f"/api/v1/kyc/submissions/upload?document_type={doc_type}",
                content=payload_bytes[:8] + b"0" * max_bytes,
                headers={**donor_headers, "Content-Type": mime_type},
            )
            assert oversized_resp.status_code == 413

            # Valid binary upload succeeds (simulating Flutter BwpApiClient.postBytes)
            ok_resp = api_client.post(
                f"/api/v1/kyc/submissions/upload?document_type={doc_type}",
                content=payload_bytes,
                headers={**donor_headers, "Content-Type": mime_type},
            )
            assert ok_resp.status_code == 201
            submission_id = ok_resp.json()["id"]

            # Retrying the upload while SUBMITTED returns 409 without creating a duplicate doc
            dup_resp = api_client.post(
                f"/api/v1/kyc/submissions/upload?document_type={doc_type}",
                content=payload_bytes,
                headers={**donor_headers, "Content-Type": mime_type},
            )
            assert dup_resp.status_code == 409

            docs_for_sub = list(
                db_session.scalars(
                    select(KYCDocument).where(KYCDocument.submission_id == uuid.UUID(submission_id))
                ).all()
            )
            assert len(docs_for_sub) == 1
            assert docs_for_sub[0].content_type == mime_type
            assert docs_for_sub[0].size_bytes == len(payload_bytes)

            # Super Admin retrieves and decrypts exact original file bytes
            dl_resp = api_client.get(
                f"/api/v1/kyc/submissions/{submission_id}/document",
                headers=sa_headers,
            )
            assert dl_resp.status_code == 200
            assert dl_resp.headers["content-type"].startswith(mime_type)
            assert dl_resp.content == payload_bytes

            # Super Admin approves after verifying stored document
            rev_resp = api_client.post(
                f"/api/v1/kyc/submissions/{submission_id}/review",
                json={"action": "APPROVE", "remarks": f"Verified {mime_type}"},
                headers=sa_headers,
            )
            assert rev_resp.status_code == 200
            assert rev_resp.json()["submission"]["status"] == "APPROVED"

            db_session.refresh(donor)
            assert donor.kyc_status == KYCStatus.APPROVED
    finally:
        app.dependency_overrides.pop(get_kyc_storage, None)
        storage.close()


def test_kyc_db_commit_failure_deletes_orphaned_supabase_object(
    api_client: TestClient,
    db_session: Session,
) -> None:
    """When PostgreSQL commit fails after Supabase upload, delete the orphaned ciphertext."""
    donor = _seed_user(db_session, email="db-fail@bwp.org", role_name="DONOR")
    donor_headers = _auth_headers(donor, ["DONOR"])

    transport = _MemorySupabaseTransport()
    storage = KYCObjectStorage(
        supabase_url="https://scwaolrnqowcuzjnebdt.supabase.co",
        secret_key="sb_secret_synthetic-test-key",
        encryption_key=b"\x33" * 32,
        transport=transport,
    )
    app.dependency_overrides[get_kyc_storage] = lambda: storage

    try:
        with patch.object(
            Session,
            "commit",
            side_effect=OperationalError("commit", {}, Exception("simulated db error")),
        ):
            resp = api_client.post(
                "/api/v1/kyc/submissions/upload?document_type=PAN",
                content=_synthetic_pdf(),
                headers={**donor_headers, "Content-Type": "application/pdf"},
            )
        assert resp.status_code == 503
        # Ciphertext uploaded before DB commit failure must be removed from Supabase Storage
        assert transport.objects == {}
        assert any(req.method == "DELETE" for req in transport.requests)
        assert db_session.scalar(select(func.count()).select_from(KYCSubmission)) == 0
        assert db_session.scalar(select(func.count()).select_from(KYCDocument)) == 0
    finally:
        app.dependency_overrides.pop(get_kyc_storage, None)
        storage.close()


def test_legacy_metadata_only_kyc_endpoint_is_retired(
    api_client: TestClient,
    db_session: Session,
) -> None:
    """POST /api/v1/kyc/submissions must reject reference-only payloads without DB writes."""
    donor = _seed_user(db_session, email="legacy-retired@bwp.org", role_name="DONOR")
    donor_headers = _auth_headers(donor, ["DONOR"])

    resp = api_client.post(
        "/api/v1/kyc/submissions",
        json={"document_type": "PAN", "document_reference": "legacy-ref-only"},
        headers=donor_headers,
    )
    assert resp.status_code == 410
    assert "/api/v1/kyc/submissions/upload" in resp.json()["error"]["message"]
    assert db_session.scalar(select(func.count()).select_from(KYCSubmission)) == 0
    assert db_session.scalar(select(func.count()).select_from(KYCDocument)) == 0
