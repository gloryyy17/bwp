"""Application-level encryption and private Supabase Storage for KYC documents."""

import base64
import binascii
import re
import secrets
import uuid
from urllib.parse import quote

import httpx
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import Settings
from app.models.kyc import KYCDocument
from app.models.organization import OrganizationDocument, OrganizationDocumentKind

KYC_BUCKET = "kyc-documents"
_DOCUMENT_SIGNATURES: dict[str, bytes] = {
    "application/pdf": b"%PDF-",
    "image/jpeg": b"\xff\xd8\xff",
    "image/png": b"\x89PNG\r\n\x1a\n",
}
_NONCE_LENGTH = 12
_DATA_KEY_LENGTH = 32
_GCM_TAG_LENGTH = 16


class KYCStorageError(Exception):
    """Raised when KYC encryption or private-object storage fails."""


def validate_document(data: bytes, content_type: str, max_size: int) -> str:
    """Validate allowed document type, signature, and size before encryption."""
    if not data:
        raise ValueError("The uploaded document is empty.")
    if len(data) > max_size:
        raise OverflowError("The uploaded document exceeds the configured size limit.")
    if content_type == "application/octet-stream":
        content_type = next(
            (
                media_type
                for media_type, signature in _DOCUMENT_SIGNATURES.items()
                if data.startswith(signature)
            ),
            "",
        )
    signature = _DOCUMENT_SIGNATURES.get(content_type)
    if signature is None or not data.startswith(signature):
        raise ValueError("Only valid PDF, JPEG, or PNG documents are accepted.")
    return content_type


class KYCObjectStorage:
    """Encrypt documents locally and store ciphertext in a private Supabase bucket."""

    def __init__(
        self,
        *,
        supabase_url: str,
        secret_key: str,
        encryption_key: bytes,
        max_file_size_bytes: int = 10 * 1024 * 1024,
        client: httpx.Client | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        if not secret_key.startswith("sb_secret_"):
            raise KYCStorageError("A Supabase secret API key is not configured.")
        try:
            parsed_url = httpx.URL(supabase_url)
        except httpx.InvalidURL as exc:
            raise KYCStorageError("Supabase project URL is invalid.") from exc
        if (
            parsed_url.scheme != "https"
            or not parsed_url.host
            or parsed_url.path not in ("", "/")
            or parsed_url.query
            or parsed_url.fragment
        ):
            raise KYCStorageError("Supabase must be configured with an HTTPS project URL.")
        if len(encryption_key) != _DATA_KEY_LENGTH:
            raise KYCStorageError("KYC encryption key must decode to exactly 32 bytes.")

        self._encryption_key = encryption_key
        self._max_file_size_bytes = max_file_size_bytes
        self._client = client or httpx.Client(
            base_url=str(parsed_url).rstrip("/"),
            headers={
                "apikey": secret_key,
            },
            timeout=httpx.Timeout(30.0),
            follow_redirects=False,
            transport=transport,
        )

    @classmethod
    def from_settings(cls, settings: Settings) -> "KYCObjectStorage":
        supabase_url = settings.SUPABASE_URL
        secret_key = settings.SUPABASE_SECRET_KEY
        encryption_key_setting = settings.KYC_ENCRYPTION_KEY
        if supabase_url is None or secret_key is None or encryption_key_setting is None:
            raise KYCStorageError("Secure KYC storage is not configured.")

        try:
            encryption_key = base64.b64decode(
                encryption_key_setting.get_secret_value(),
                validate=True,
            )
        except (binascii.Error, ValueError) as exc:
            raise KYCStorageError("KYC encryption key configuration is invalid.") from exc

        return cls(
            supabase_url=supabase_url,
            secret_key=secret_key.get_secret_value(),
            encryption_key=encryption_key,
            max_file_size_bytes=settings.KYC_MAX_FILE_SIZE_BYTES,
        )

    def ensure_private_bucket(self) -> bool:
        """Create the configured private bucket, or verify its existing access settings."""
        try:
            response = self._client.post(
                "/storage/v1/bucket",
                json={
                    "id": KYC_BUCKET,
                    "name": KYC_BUCKET,
                    "public": False,
                    "file_size_limit": self._max_file_size_bytes,
                    "allowed_mime_types": ["application/octet-stream"],
                },
            )
            if response.is_success:
                return True
            if response.status_code not in (400, 409):
                response.raise_for_status()

            existing = self._client.get(f"/storage/v1/bucket/{KYC_BUCKET}")
            existing.raise_for_status()
            try:
                bucket = existing.json()
            except ValueError as exc:
                raise KYCStorageError("Supabase returned invalid bucket metadata.") from exc
            if bucket.get("public") is not False:
                raise KYCStorageError(
                    "The existing KYC bucket is not private; review it before changing access."
                )
            allowed_types = bucket.get("allowed_mime_types")
            if allowed_types and "application/octet-stream" not in allowed_types:
                raise KYCStorageError(
                    "The existing KYC bucket does not allow encrypted document objects."
                )
            size_limit = bucket.get("file_size_limit")
            if size_limit is not None and size_limit < self._max_file_size_bytes:
                raise KYCStorageError(
                    "The existing KYC bucket limit is below KYC_MAX_FILE_SIZE_BYTES."
                )
            return False
        except httpx.HTTPError as exc:
            raise KYCStorageError("Could not verify or create the private KYC bucket.") from exc

    def _store_envelope(
        self,
        *,
        owner_id: uuid.UUID,
        document_id: uuid.UUID,
        key_prefix: str,
        aad_namespace: str,
        data: bytes,
        content_type: str,
        allowed_content_types: set[str] | None = None,
    ) -> tuple[str, bytes, bytes, str]:
        content_type = validate_document(data, content_type, self._max_file_size_bytes)
        if allowed_content_types is not None and content_type not in allowed_content_types:
            allowed_label = ", ".join(sorted(allowed_content_types))
            raise ValueError(f"Only {allowed_label} files are accepted.")
        object_key = f"{key_prefix}/{uuid.uuid4().hex}.enc"
        nonce = secrets.token_bytes(_NONCE_LENGTH)
        wrap_nonce = secrets.token_bytes(_NONCE_LENGTH)
        data_key = bytearray(secrets.token_bytes(_DATA_KEY_LENGTH))
        try:
            ciphertext = AESGCM(bytes(data_key)).encrypt(
                nonce,
                data,
                self._associated_data(
                    aad_namespace,
                    owner_id,
                    document_id,
                    content_type,
                    len(data),
                ),
            )
            encrypted_data_key = wrap_nonce + AESGCM(self._encryption_key).encrypt(
                wrap_nonce,
                bytes(data_key),
                self._key_associated_data_for(aad_namespace, owner_id, document_id),
            )
            response = self._client.post(
                self._object_url(object_key),
                content=ciphertext,
                headers={
                    "Content-Type": "application/octet-stream",
                    "x-upsert": "false",
                },
            )
            response.raise_for_status()
            return object_key, encrypted_data_key, nonce, content_type
        except (httpx.HTTPError, InvalidTag, ValueError) as exc:
            raise KYCStorageError("Encrypted document storage failed.") from exc
        finally:
            data_key[:] = b"\x00" * len(data_key)

    def _retrieve_envelope(
        self,
        *,
        owner_id: uuid.UUID,
        document_id: uuid.UUID,
        key_prefix: str,
        aad_namespace: str,
        object_key: str,
        encrypted_data_key: bytes,
        nonce: bytes,
        content_type: str,
        size_bytes: int,
    ) -> bytes:
        if not 0 < size_bytes <= self._max_file_size_bytes:
            raise KYCStorageError("Stored document has an invalid size.")
        if (
            content_type not in _DOCUMENT_SIGNATURES
            or len(nonce) != _NONCE_LENGTH
            or len(encrypted_data_key) != _NONCE_LENGTH + _DATA_KEY_LENGTH + _GCM_TAG_LENGTH
            or not re.fullmatch(rf"{re.escape(key_prefix)}/[0-9a-f]{{32}}\.enc", object_key)
        ):
            raise KYCStorageError("Stored document metadata is invalid.")

        data_key = bytearray()
        try:
            response = self._client.get(self._object_url(object_key))
            response.raise_for_status()
            ciphertext = response.content
            if len(ciphertext) != size_bytes + _GCM_TAG_LENGTH:
                raise KYCStorageError("Stored document has an invalid encrypted length.")

            wrap_nonce = encrypted_data_key[:_NONCE_LENGTH]
            wrapped_key = encrypted_data_key[_NONCE_LENGTH:]
            data_key.extend(
                AESGCM(self._encryption_key).decrypt(
                    wrap_nonce,
                    wrapped_key,
                    self._key_associated_data_for(aad_namespace, owner_id, document_id),
                )
            )
            if len(data_key) != _DATA_KEY_LENGTH:
                raise KYCStorageError("Stored data key has an invalid length.")
            return AESGCM(bytes(data_key)).decrypt(
                nonce,
                ciphertext,
                self._associated_data(
                    aad_namespace,
                    owner_id,
                    document_id,
                    content_type,
                    size_bytes,
                ),
            )
        except (httpx.HTTPError, InvalidTag, ValueError) as exc:
            raise KYCStorageError("Encrypted document retrieval or decryption failed.") from exc
        finally:
            data_key[:] = b"\x00" * len(data_key)

    def store(
        self,
        *,
        submission_id: uuid.UUID,
        document_id: uuid.UUID,
        data: bytes,
        content_type: str,
    ) -> KYCDocument:
        object_key, encrypted_data_key, nonce, normalized_type = self._store_envelope(
            owner_id=submission_id,
            document_id=document_id,
            key_prefix="kyc/v1",
            aad_namespace="bwp-kyc",
            data=data,
            content_type=content_type,
        )
        return KYCDocument(
            id=document_id,
            submission_id=submission_id,
            object_key=object_key,
            encrypted_data_key=encrypted_data_key,
            nonce=nonce,
            content_type=normalized_type,
            size_bytes=len(data),
        )

    def retrieve(self, document: KYCDocument) -> bytes:
        if document.legacy_encryption_key_reference is not None:
            raise KYCStorageError(
                "Legacy KYC documents require an explicit storage migration before retrieval."
            )
        return self._retrieve_envelope(
            owner_id=document.submission_id,
            document_id=document.id,
            key_prefix="kyc/v1",
            aad_namespace="bwp-kyc",
            object_key=document.object_key,
            encrypted_data_key=document.encrypted_data_key,
            nonce=document.nonce,
            content_type=document.content_type,
            size_bytes=document.size_bytes,
        )

    def store_organization_document(
        self,
        *,
        organization_id: uuid.UUID,
        document_id: uuid.UUID,
        document_kind: OrganizationDocumentKind,
        uploaded_by_user_id: uuid.UUID,
        data: bytes,
        content_type: str,
        original_filename: str | None = None,
    ) -> OrganizationDocument:
        allowed_types = (
            {"image/jpeg", "image/png"} if document_kind == OrganizationDocumentKind.LOGO else None
        )
        object_key, encrypted_data_key, nonce, normalized_type = self._store_envelope(
            owner_id=organization_id,
            document_id=document_id,
            key_prefix="org/v1",
            aad_namespace="bwp-org",
            data=data,
            content_type=content_type,
            allowed_content_types=allowed_types,
        )
        return OrganizationDocument(
            id=document_id,
            organization_id=organization_id,
            document_kind=document_kind,
            object_key=object_key,
            encrypted_data_key=encrypted_data_key,
            nonce=nonce,
            content_type=normalized_type,
            size_bytes=len(data),
            original_filename=original_filename[:255] if original_filename else None,
            uploaded_by_user_id=uploaded_by_user_id,
        )

    def retrieve_organization_document(self, document: OrganizationDocument) -> bytes:
        return self._retrieve_envelope(
            owner_id=document.organization_id,
            document_id=document.id,
            key_prefix="org/v1",
            aad_namespace="bwp-org",
            object_key=document.object_key,
            encrypted_data_key=document.encrypted_data_key,
            nonce=document.nonce,
            content_type=document.content_type,
            size_bytes=document.size_bytes,
        )

    def delete(self, object_key: str) -> None:
        if not re.fullmatch(r"(?:kyc|org)/v1/[0-9a-f]{32}\.enc", object_key):
            raise KYCStorageError("KYC object path is invalid.")
        try:
            response = self._client.request(
                "DELETE",
                f"/storage/v1/object/{KYC_BUCKET}",
                json={"prefixes": [object_key]},
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise KYCStorageError("KYC object cleanup failed.") from exc

    @staticmethod
    def _object_url(object_key: str) -> str:
        return f"/storage/v1/object/{KYC_BUCKET}/{quote(object_key, safe='/')}"

    @staticmethod
    def _key_associated_data(submission_id: uuid.UUID, document_id: uuid.UUID) -> bytes:
        return KYCObjectStorage._key_associated_data_for("bwp-kyc", submission_id, document_id)

    @staticmethod
    def _key_associated_data_for(
        aad_namespace: str,
        owner_id: uuid.UUID,
        document_id: uuid.UUID,
    ) -> bytes:
        return f"{aad_namespace}-key:{owner_id}:{document_id}".encode("ascii")

    @staticmethod
    def _document_associated_data(
        submission_id: uuid.UUID,
        document_id: uuid.UUID,
        content_type: str,
        size_bytes: int,
    ) -> bytes:
        return KYCObjectStorage._associated_data(
            "bwp-kyc",
            submission_id,
            document_id,
            content_type,
            size_bytes,
        )

    @staticmethod
    def _associated_data(
        aad_namespace: str,
        owner_id: uuid.UUID,
        document_id: uuid.UUID,
        content_type: str,
        size_bytes: int,
    ) -> bytes:
        return f"{aad_namespace}:{owner_id}:{document_id}:{content_type}:{size_bytes}".encode(
            "ascii"
        )

    def close(self) -> None:
        """Close the underlying HTTP connection pool."""
        self._client.close()
