"""Admin API endpoints for registered welfare organizations and encrypted documents."""

from __future__ import annotations

import uuid

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    Response,
    UploadFile,
    status,
)
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_request_context, require_roles
from app.api.v1.kyc import get_kyc_storage
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.models.organization import OrganizationDocumentKind, OrganizationStatus
from app.models.user import User
from app.schemas.organization import (
    OrganizationCreateRequest,
    OrganizationDocumentRead,
    OrganizationListRead,
    OrganizationRead,
    OrganizationRegisterRequest,
    OrganizationReviewRequest,
    OrganizationUpdateRequest,
    PublicOrganizationListRead,
)
from app.services.audit import RequestContext
from app.services.kyc_storage import KYCObjectStorage
from app.services.organization import (
    create_organization,
    download_organization_document,
    download_public_organization_logo,
    get_organization_detail,
    list_organizations,
    list_public_organizations,
    register_organization_with_account,
    review_organization,
    update_organization,
    upload_organization_document,
)

router = APIRouter(prefix="/admin/organizations", tags=["Organizations"])
public_router = APIRouter(prefix="/organizations", tags=["Organizations"])


@public_router.post(
    "/register",
    response_model=OrganizationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Register an organization and owner account from the APK",
)
async def register_organization(
    request: Request,
    organization_name: str = Form(...),
    email: str = Form(...),
    phone: str = Form(...),
    concerned_person: str = Form(...),
    password: str = Form(...),
    address: str = Form(...),
    city: str | None = Form(default=None),
    state: str | None = Form(default=None),
    country: str = Form(default="India"),
    pan_number: str | None = Form(default=None),
    certificate: UploadFile | None = File(default=None),
    logo: UploadFile | None = File(default=None),
    pan_card: UploadFile | None = File(default=None),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    context: RequestContext = Depends(get_request_context),
) -> OrganizationRead:
    """Onboard an organization from multipart form data with hashed password & encrypted docs."""
    try:
        payload = OrganizationRegisterRequest.model_validate(
            {
                "organization_name": organization_name,
                "email": email,
                "phone": phone,
                "concerned_person": concerned_person,
                "password": password,
                "address": address,
                "city": city,
                "state": state,
                "country": country,
                "pan_number": pan_number,
            }
        )
    except ValidationError as exc:
        invalid_fields = sorted({str(err.get("loc", ("field",))[-1]) for err in exc.errors()})
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Invalid registration fields: {', '.join(invalid_fields)}.",
        ) from exc

    max_bytes = settings.KYC_MAX_FILE_SIZE_BYTES
    documents: list[tuple[OrganizationDocumentKind, bytes, str, str | None]] = []
    file_entries: list[tuple[OrganizationDocumentKind, UploadFile | None]] = [
        (OrganizationDocumentKind.CERTIFICATE, certificate),
        (OrganizationDocumentKind.LOGO, logo),
        (OrganizationDocumentKind.PAN_CARD, pan_card),
    ]
    for kind, upload in file_entries:
        if upload is None:
            continue
        content = await upload.read(max_bytes + 1)
        if not upload.filename and not content:
            continue
        if len(content) > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail="Uploaded document exceeds the configured size limit.",
            )
        content_type = (
            (upload.content_type or "application/octet-stream").split(";")[0].strip().lower()
        )
        documents.append((kind, content, content_type, upload.filename))

    storage: KYCObjectStorage | None = None
    if documents:
        storage_provider = request.app.dependency_overrides.get(get_kyc_storage, get_kyc_storage)
        storage = storage_provider()

    return register_organization_with_account(
        db,
        payload=payload,
        documents=documents,
        max_file_size_bytes=max_bytes,
        storage=storage,
        context=context,
    )


@public_router.get(
    "/me",
    response_model=OrganizationListRead,
    summary="List organizations registered by the authenticated account",
)
def get_my_organizations(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrganizationListRead:
    """Return verification status and review remarks for the caller's organizations."""
    return list_organizations(db, owner_user_id=current_user.id, limit=limit, offset=offset)


@public_router.get(
    "/public",
    response_model=PublicOrganizationListRead,
    summary="List approved/active organizations for public APK display (non-PII)",
)
def get_public_organizations(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> PublicOrganizationListRead:
    """Return approved and active organizations without exposing PII or private docs."""
    return list_public_organizations(db, limit=limit, offset=offset)


@public_router.get(
    "/public/{organization_id}/logo",
    summary="Fetch public logo image for an approved/active organization",
)
def get_public_organization_logo(
    organization_id: uuid.UUID,
    db: Session = Depends(get_db),
    storage: KYCObjectStorage = Depends(get_kyc_storage),
) -> Response:
    """Serve decrypted organization logo only when the organization is approved/active."""
    plaintext, doc = download_public_organization_logo(
        db,
        organization_id=organization_id,
        storage=storage,
    )
    return Response(
        content=plaintext,
        media_type=doc.content_type,
        headers={
            "Cache-Control": "public, max-age=300",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.get(
    "",
    response_model=OrganizationListRead,
    summary="List registered organizations (Admin only)",
)
def get_organizations(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    search: str | None = Query(default=None),
    status_filter: OrganizationStatus | None = Query(default=None, alias="status"),
    _: User = Depends(require_roles("SUPER_ADMIN", "ADMIN")),
    db: Session = Depends(get_db),
) -> OrganizationListRead:
    """Return registered organizations with document metadata for the Admin Dashboard."""
    return list_organizations(
        db,
        search=search,
        status_filter=status_filter,
        limit=limit,
        offset=offset,
    )


@router.post(
    "",
    response_model=OrganizationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new organization (Admin only)",
)
def post_organization(
    payload: OrganizationCreateRequest,
    actor: User = Depends(require_roles("SUPER_ADMIN", "ADMIN")),
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
) -> OrganizationRead:
    """Register an organization with contact details, address, country, and PAN info."""
    return create_organization(db, payload=payload, actor=actor, context=context)


@router.get(
    "/{organization_id}",
    response_model=OrganizationRead,
    summary="Get registered organization details (Admin only)",
)
def get_organization(
    organization_id: uuid.UUID,
    _: User = Depends(require_roles("SUPER_ADMIN", "ADMIN")),
    db: Session = Depends(get_db),
) -> OrganizationRead:
    """Return full details for one registered organization."""
    return get_organization_detail(db, organization_id)


@router.post(
    "/{organization_id}/review",
    response_model=OrganizationRead,
    summary="Approve, reject, or suspend a registered organization (Admin only)",
)
def post_organization_review(
    organization_id: uuid.UUID,
    payload: OrganizationReviewRequest,
    actor: User = Depends(require_roles("SUPER_ADMIN", "ADMIN")),
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
) -> OrganizationRead:
    """Apply verification decision, remarks, reviewer metadata, and audit trail."""
    return review_organization(
        db,
        organization_id=organization_id,
        reviewer=actor,
        action=payload.action,
        remarks=payload.remarks,
        context=context,
    )


@router.patch(
    "/{organization_id}",
    response_model=OrganizationRead,
    summary="Update registered organization details (Admin only)",
)
def patch_organization(
    organization_id: uuid.UUID,
    payload: OrganizationUpdateRequest,
    actor: User = Depends(require_roles("SUPER_ADMIN", "ADMIN")),
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
) -> OrganizationRead:
    """Update organization profile fields or status."""
    return update_organization(
        db,
        organization_id=organization_id,
        payload=payload,
        actor=actor,
        context=context,
    )


@router.post(
    "/{organization_id}/documents/{document_kind}",
    response_model=OrganizationDocumentRead,
    status_code=status.HTTP_201_CREATED,
    summary="Upload organization certificate, logo, or PAN card (Admin only)",
)
async def post_organization_document(
    organization_id: uuid.UUID,
    document_kind: OrganizationDocumentKind,
    file: UploadFile = File(...),
    actor: User = Depends(require_roles("SUPER_ADMIN", "ADMIN")),
    db: Session = Depends(get_db),
    storage: KYCObjectStorage = Depends(get_kyc_storage),
    settings: Settings = Depends(get_settings),
    context: RequestContext = Depends(get_request_context),
) -> OrganizationDocumentRead:
    """Encrypt and upload a certificate, logo, or PAN card document for an organization."""
    max_bytes = settings.KYC_MAX_FILE_SIZE_BYTES
    content = await file.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="Uploaded document exceeds the configured size limit.",
        )
    content_type = (file.content_type or "application/octet-stream").split(";")[0].strip().lower()
    return upload_organization_document(
        db,
        organization_id=organization_id,
        document_kind=document_kind,
        data=content,
        content_type=content_type,
        original_filename=file.filename,
        actor=actor,
        storage=storage,
        context=context,
    )


@router.get(
    "/{organization_id}/documents/{document_kind}",
    summary="Download decrypted organization certificate, logo, or PAN card (Admin only)",
)
def get_organization_document(
    organization_id: uuid.UUID,
    document_kind: OrganizationDocumentKind,
    actor: User = Depends(require_roles("SUPER_ADMIN", "ADMIN")),
    db: Session = Depends(get_db),
    storage: KYCObjectStorage = Depends(get_kyc_storage),
    context: RequestContext = Depends(get_request_context),
) -> Response:
    """Decrypt and return the uploaded certificate, logo, or PAN card."""
    plaintext, doc = download_organization_document(
        db,
        organization_id=organization_id,
        document_kind=document_kind,
        actor=actor,
        storage=storage,
        context=context,
    )
    ext = {"application/pdf": "pdf", "image/jpeg": "jpg", "image/png": "png"}.get(
        doc.content_type, "bin"
    )
    return Response(
        content=plaintext,
        media_type=doc.content_type,
        headers={
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Disposition": (
                f'inline; filename="{document_kind.value.lower()}-{organization_id}.{ext}"'
            ),
        },
    )
