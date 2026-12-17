"""Tests for encrypted KYC objects stored through the Supabase Storage API."""

import base64
import json
import secrets
import uuid
from io import BytesIO
from pathlib import Path

import httpx
import pytest
from reportlab.pdfgen import canvas

from app.core.config import Settings
from app.services.kyc_storage import KYCObjectStorage, KYCStorageError, validate_document


class _MemorySupabaseTransport(httpx.BaseTransport):
    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}
        self.bucket_exists = False
        self.bucket_public = False
        self.requests: list[httpx.Request] = []
        self.fail_upload = False

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        path = request.url.path
        if path == "/storage/v1/bucket" and request.method == "POST":
            if self.bucket_exists:
                return httpx.Response(409, request=request)
            body = json.loads(request.content)
            self.bucket_exists = True
            self.bucket_public = body["public"]
            return httpx.Response(200, json=body, request=request)
        if path == "/storage/v1/bucket/kyc-documents" and request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "id": "kyc-documents",
                    "public": self.bucket_public,
                    "file_size_limit": 10 * 1024 * 1024,
                    "allowed_mime_types": ["application/octet-stream"],
                },
                request=request,
            )
        object_prefix = "/storage/v1/object/kyc-documents/"
        if path.startswith(object_prefix):
            object_key = path[len(object_prefix) :]
            if request.method == "POST":
                if self.fail_upload:
                    return httpx.Response(500, request=request)
                self.objects[object_key] = request.content
                return httpx.Response(200, json={"Key": object_key}, request=request)
            if request.method == "GET":
                content = self.objects.get(object_key)
                if content is None:
                    return httpx.Response(404, request=request)
                return httpx.Response(200, content=content, request=request)
        if path == "/storage/v1/object/kyc-documents" and request.method == "DELETE":
            for object_key in json.loads(request.content)["prefixes"]:
                self.objects.pop(object_key, None)
            return httpx.Response(200, json={"message": "deleted"}, request=request)
        return httpx.Response(404, request=request)


def _storage(
    transport: _MemorySupabaseTransport,
    encryption_key: bytes | None = None,
) -> KYCObjectStorage:
    return KYCObjectStorage(
        supabase_url="https://scwaolrnqowcuzjnebdt.supabase.co",
        secret_key="sb_secret_synthetic-test-key",
        encryption_key=encryption_key or secrets.token_bytes(32),
        transport=transport,
    )


def _synthetic_pdf() -> bytes:
    document = BytesIO()
    pdf = canvas.Canvas(document, pagesize=(300, 200))
    pdf.drawString(40, 150, "Synthetic BWP KYC test document")
    pdf.showPage()
    pdf.save()
    return document.getvalue()


def test_synthetic_pdf_round_trip_is_encrypted_before_supabase_upload(
    tmp_path: Path,
) -> None:
    transport = _MemorySupabaseTransport()
    storage = _storage(transport, b"\x11" * 32)
    original = _synthetic_pdf()
    pdf_path = tmp_path / "BWP_TEST_KYC.pdf"
    pdf_path.write_bytes(original)
    document = storage.store(
        submission_id=uuid.uuid4(),
        document_id=uuid.uuid4(),
        data=pdf_path.read_bytes(),
        content_type="application/pdf",
    )

    stored_content = transport.objects[document.object_key]
    assert stored_content != original
    assert original not in stored_content
    assert storage.retrieve(document) == original
    assert original.startswith(b"%PDF-")
    assert original.rstrip().endswith(b"%%EOF")
    storage.close()


def test_private_bucket_creation_and_existing_public_bucket_rejection() -> None:
    transport = _MemorySupabaseTransport()
    storage = _storage(transport)

    assert storage.ensure_private_bucket() is True
    create_request = transport.requests[0]
    assert json.loads(create_request.content)["public"] is False
    assert storage.ensure_private_bucket() is False

    transport.bucket_public = True
    with pytest.raises(KYCStorageError, match="not private"):
        storage.ensure_private_bucket()
    storage.close()


def test_tampered_ciphertext_and_wrong_encryption_key_are_rejected() -> None:
    transport = _MemorySupabaseTransport()
    storage = _storage(transport, b"\x22" * 32)
    document = storage.store(
        submission_id=uuid.uuid4(),
        document_id=uuid.uuid4(),
        data=b"%PDF-1.7 synthetic test",
        content_type="application/pdf",
    )
    stored = transport.objects[document.object_key]
    transport.objects[document.object_key] = stored[:-1] + bytes([stored[-1] ^ 1])

    with pytest.raises(KYCStorageError):
        storage.retrieve(document)

    transport.objects[document.object_key] = stored
    wrong_key_storage = _storage(transport, b"\x33" * 32)
    with pytest.raises(KYCStorageError):
        wrong_key_storage.retrieve(document)
    storage.close()
    wrong_key_storage.close()


def test_modified_encryption_metadata_is_rejected() -> None:
    transport = _MemorySupabaseTransport()
    storage = _storage(transport, b"\x44" * 32)
    document = storage.store(
        submission_id=uuid.uuid4(),
        document_id=uuid.uuid4(),
        data=b"%PDF-1.7 synthetic test",
        content_type="application/pdf",
    )
    document.submission_id = uuid.uuid4()

    with pytest.raises(KYCStorageError):
        storage.retrieve(document)
    storage.close()


def test_legacy_key_metadata_is_not_used_for_supabase_retrieval() -> None:
    transport = _MemorySupabaseTransport()
    storage = _storage(transport, b"\x44" * 32)
    document = storage.store(
        submission_id=uuid.uuid4(),
        document_id=uuid.uuid4(),
        data=b"%PDF-1.7 synthetic test",
        content_type="application/pdf",
    )
    document.legacy_encryption_key_reference = "preserved-legacy-reference"
    request_count = len(transport.requests)

    with pytest.raises(KYCStorageError, match="explicit storage migration"):
        storage.retrieve(document)

    assert len(transport.requests) == request_count
    storage.close()


def test_secret_key_and_document_bytes_are_not_logged(caplog: pytest.LogCaptureFixture):
    transport = _MemorySupabaseTransport()
    storage = _storage(transport, b"\x55" * 32)
    original = b"%PDF-1.7 synthetic test"
    with caplog.at_level("DEBUG"):
        storage.store(
            submission_id=uuid.uuid4(),
            document_id=uuid.uuid4(),
            data=original,
            content_type="application/pdf",
        )

    assert "sb_secret_synthetic-test-key" not in caplog.text
    assert original.decode() not in caplog.text
    assert all(
        request.headers["apikey"] == "sb_secret_synthetic-test-key"
        and "authorization" not in request.headers
        for request in transport.requests
    )
    storage.close()


@pytest.mark.parametrize(
    ("data", "content_type"),
    [
        (b"%PDF-1.7 sample", "application/pdf"),
        (b"\xff\xd8\xffsample", "image/jpeg"),
        (b"\x89PNG\r\n\x1a\nsample", "image/png"),
        (b"%PDF-1.7 sample", "application/octet-stream"),
    ],
)
def test_document_validation_accepts_supported_signatures(
    data: bytes,
    content_type: str,
) -> None:
    assert validate_document(data, content_type, 1024) in {
        "application/pdf",
        "image/jpeg",
        "image/png",
    }


def test_document_validation_rejects_mismatched_signature() -> None:
    with pytest.raises(ValueError):
        validate_document(b"not a document", "application/pdf", 1024)


def test_document_validation_rejects_oversized_input() -> None:
    with pytest.raises(OverflowError):
        validate_document(b"%PDF-1.7" + b"x" * 10, "application/pdf", 8)


def test_storage_fails_closed_without_supabase_configuration() -> None:
    settings = Settings(
        ENVIRONMENT="testing",
        DATABASE_URL="sqlite://",
        SECRET_KEY="test-only-secret-key-at-least-32-chars",
    )

    with pytest.raises(KYCStorageError):
        KYCObjectStorage.from_settings(settings)


def test_settings_require_a_valid_base64_256_bit_encryption_key() -> None:
    base64_key = base64.b64encode(b"\x66" * 32).decode()
    settings = Settings(
        ENVIRONMENT="testing",
        DATABASE_URL="sqlite://",
        SECRET_KEY="test-only-secret-key-at-least-32-chars",
        SUPABASE_URL="https://scwaolrnqowcuzjnebdt.supabase.co",
        SUPABASE_SECRET_KEY="sb_secret_synthetic-test-key",
        KYC_ENCRYPTION_KEY=base64_key,
    )

    storage = KYCObjectStorage.from_settings(settings)
    storage.close()

    invalid_settings = Settings(
        ENVIRONMENT="testing",
        DATABASE_URL="sqlite://",
        SECRET_KEY="test-only-secret-key-at-least-32-chars",
        SUPABASE_URL="https://scwaolrnqowcuzjnebdt.supabase.co",
        SUPABASE_SECRET_KEY="sb_secret_synthetic-test-key",
        KYC_ENCRYPTION_KEY="not-base64",
    )
    with pytest.raises(KYCStorageError):
        KYCObjectStorage.from_settings(invalid_settings)


def test_legacy_service_role_jwt_is_not_accepted() -> None:
    with pytest.raises(KYCStorageError, match="secret API key"):
        KYCObjectStorage(
            supabase_url="https://scwaolrnqowcuzjnebdt.supabase.co",
            secret_key="eyJsynthetic-legacy-service-role-jwt",
            encryption_key=b"\x77" * 32,
        )


def test_delete_removes_encrypted_object() -> None:
    transport = _MemorySupabaseTransport()
    storage = _storage(transport, b"\x88" * 32)
    doc = storage.store(
        submission_id=uuid.uuid4(),
        document_id=uuid.uuid4(),
        data=_synthetic_pdf(),
        content_type="application/pdf",
    )
    assert doc.object_key in transport.objects

    storage.delete(doc.object_key)

    assert doc.object_key not in transport.objects
    storage.close()
