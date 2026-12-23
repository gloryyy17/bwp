"""Organization registration, lookup, and encrypted document workflows."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.access import Role, UserRole
from app.models.organization import (
    Organization,
    OrganizationDocument,
    OrganizationDocumentKind,
    OrganizationStatus,
)
from app.models.user import User
from app.schemas.auth import RoleName
from app.schemas.organization import (
    OrganizationCreateRequest,
    OrganizationDocumentRead,
    OrganizationListRead,
    OrganizationRead,
    OrganizationRegisterRequest,
    OrganizationReviewAction,
    OrganizationUpdateRequest,
    PublicOrganizationListRead,
    PublicOrganizationRead,
)
from app.services.audit import RequestContext, record_audit_event
from app.services.kyc_storage import KYCObjectStorage, KYCStorageError, validate_document


def _reviewer_names_map(db: Session, orgs: list[Organization]) -> dict[uuid.UUID, str]:
    reviewer_ids = list({org.reviewed_by for org in orgs if org.reviewed_by is not None})
    if not reviewer_ids:
        return {}
    rows = db.execute(select(User.id, User.full_name).where(User.id.in_(reviewer_ids))).all()
    return {row[0]: row[1] for row in rows}


def _to_org_read(
    org: Organization,
    documents: list[OrganizationDocument],
    reviewer_names: dict[uuid.UUID, str] | None = None,
) -> OrganizationRead:
    return OrganizationRead(
        id=org.id,
        owner_user_id=org.owner_user_id,
        organization_name=org.organization_name,
        email=org.email,
        phone=org.phone,
        concerned_person=org.concerned_person,
        address=org.address,
        city=org.city,
        state=org.state,
        country=org.country,
        pan_number=org.pan_number,
        status=org.status,
        review_remarks=org.review_remarks,
        reviewed_by=org.reviewed_by,
        reviewed_by_name=(
            reviewer_names.get(org.reviewed_by)
            if reviewer_names is not None and org.reviewed_by is not None
            else None
        ),
        reviewed_at=org.reviewed_at,
        created_by_user_id=org.created_by_user_id,
        created_at=org.created_at,
        updated_at=org.updated_at,
        documents=[OrganizationDocumentRead.model_validate(doc) for doc in documents],
    )


def _documents_by_org(
    db: Session,
    org_ids: list[uuid.UUID],
) -> dict[uuid.UUID, list[OrganizationDocument]]:
    if not org_ids:
        return {}
    rows = list(
        db.scalars(
            select(OrganizationDocument)
            .where(OrganizationDocument.organization_id.in_(org_ids))
            .order_by(OrganizationDocument.document_kind.asc())
        ).all()
    )
    grouped: dict[uuid.UUID, list[OrganizationDocument]] = {}
    for doc in rows:
        grouped.setdefault(doc.organization_id, []).append(doc)
    return grouped


def list_organizations(
    db: Session,
    *,
    search: str | None = None,
    status_filter: OrganizationStatus | None = None,
    owner_user_id: uuid.UUID | None = None,
    limit: int = 50,
    offset: int = 0,
) -> OrganizationListRead:
    """List registered organizations with optional filters and batched document metadata."""
    stmt = select(Organization)
    count_stmt = select(func.count(Organization.id))

    if status_filter is not None:
        stmt = stmt.where(Organization.status == status_filter)
        count_stmt = count_stmt.where(Organization.status == status_filter)

    if owner_user_id is not None:
        stmt = stmt.where(Organization.owner_user_id == owner_user_id)
        count_stmt = count_stmt.where(Organization.owner_user_id == owner_user_id)

    term = search.strip().lower() if search else ""
    if term:
        pattern = f"%{term}%"
        filter_expr = or_(
            func.lower(Organization.organization_name).like(pattern),
            func.lower(Organization.email).like(pattern),
            func.lower(Organization.concerned_person).like(pattern),
            func.lower(func.coalesce(Organization.city, "")).like(pattern),
            func.lower(func.coalesce(Organization.state, "")).like(pattern),
            func.lower(Organization.country).like(pattern),
            func.lower(func.coalesce(Organization.pan_number, "")).like(pattern),
        )
        stmt = stmt.where(filter_expr)
        count_stmt = count_stmt.where(filter_expr)

    orgs = list(
        db.scalars(stmt.order_by(Organization.created_at.desc()).offset(offset).limit(limit)).all()
    )
    docs_map = _documents_by_org(db, [org.id for org in orgs])
    reviewer_names = _reviewer_names_map(db, orgs)
    return OrganizationListRead(
        items=[_to_org_read(org, docs_map.get(org.id, []), reviewer_names) for org in orgs],
        total=db.scalar(count_stmt) or 0,
    )


def get_organization_detail(db: Session, organization_id: uuid.UUID) -> OrganizationRead:
    """Return a single registered organization or raise 404."""
    org = db.get(Organization, organization_id)
    if org is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found.",
        )
    docs = _documents_by_org(db, [org.id]).get(org.id, [])
    reviewer_names = _reviewer_names_map(db, [org])
    return _to_org_read(org, docs, reviewer_names)


_PUBLIC_ORG_STATUSES = (OrganizationStatus.APPROVED, OrganizationStatus.ACTIVE)


def list_public_organizations(
    db: Session,
    *,
    limit: int = 50,
    offset: int = 0,
) -> PublicOrganizationListRead:
    """Return approved/active organizations with non-PII summary fields."""
    stmt = (
        select(Organization)
        .where(Organization.status.in_(_PUBLIC_ORG_STATUSES))
        .order_by(Organization.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    total = (
        db.scalar(
            select(func.count(Organization.id)).where(
                Organization.status.in_(_PUBLIC_ORG_STATUSES)
            )
        )
        or 0
    )
    orgs = list(db.scalars(stmt).all())
    org_ids = [org.id for org in orgs]
    logo_org_ids: set[uuid.UUID] = set()
    if org_ids:
        logo_org_ids = set(
            db.scalars(
                select(OrganizationDocument.organization_id).where(
                    OrganizationDocument.organization_id.in_(org_ids),
                    OrganizationDocument.document_kind == OrganizationDocumentKind.LOGO,
                )
            ).all()
        )
    return PublicOrganizationListRead(
        items=[
            PublicOrganizationRead(
                id=org.id,
                organization_name=org.organization_name,
                city=org.city,
                state=org.state,
                country=org.country,
                status=org.status,
                has_logo=org.id in logo_org_ids,
                created_at=org.created_at,
            )
            for org in orgs
        ],
        total=total,
    )


def download_public_organization_logo(
    db: Session,
    *,
    organization_id: uuid.UUID,
    storage: KYCObjectStorage,
) -> tuple[bytes, OrganizationDocument]:
    """Return decrypted logo bytes strictly for an approved or active organization."""
    org = db.get(Organization, organization_id)
    if org is None or org.status not in _PUBLIC_ORG_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization logo not found.",
        )
    doc = db.scalar(
        select(OrganizationDocument).where(
            OrganizationDocument.organization_id == org.id,
            OrganizationDocument.document_kind == OrganizationDocumentKind.LOGO,
        )
    )
    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization logo not found.",
        )
    try:
        plaintext = storage.retrieve_organization_document(doc)
    except KYCStorageError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Encrypted document storage is unavailable right now.",
        ) from exc
    return plaintext, doc


def create_organization(
    db: Session,
    *,
    payload: OrganizationCreateRequest,
    actor: User,
    context: RequestContext,
) -> OrganizationRead:
    """Register a new organization and record an immutable audit event."""
    existing = db.scalar(select(Organization.id).where(Organization.email == payload.email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An organization with this email is already registered.",
        )

    org = Organization(
        organization_name=payload.organization_name,
        email=payload.email,
        phone=payload.phone,
        concerned_person=payload.concerned_person,
        address=payload.address,
        city=payload.city,
        state=payload.state,
        country=payload.country,
        pan_number=payload.pan_number,
        created_by_user_id=actor.id,
    )
    db.add(org)
    db.flush()

    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="organization",
        entity_id=org.id,
        action="ORGANIZATION_CREATED",
        new_values={
            "organization_name": org.organization_name,
            "email": org.email,
            "city": org.city,
            "state": org.state,
            "country": org.country,
            "status": org.status.value,
        },
        context=context,
    )
    db.commit()
    db.refresh(org)
    return _to_org_read(org, [])


def register_organization_with_account(
    db: Session,
    *,
    payload: OrganizationRegisterRequest,
    documents: list[tuple[OrganizationDocumentKind, bytes, str, str | None]],
    max_file_size_bytes: int,
    storage: KYCObjectStorage | None,
    context: RequestContext,
) -> OrganizationRead:
    """Register an organization owner account, org profile, and optional encrypted documents."""
    if db.scalar(select(Organization.id).where(Organization.email == payload.email)) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An organization with this email is already registered.",
        )
    if db.scalar(select(User.id).where(User.email == payload.email)) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )
    if db.scalar(select(User.id).where(User.phone == payload.phone)) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this phone number already exists.",
        )

    # Pre-validate attachments before creating any user or organization rows.
    validated_docs: list[tuple[OrganizationDocumentKind, bytes, str, str | None]] = []
    for doc_kind, data, content_type, original_filename in documents:
        try:
            normalized_type = validate_document(data, content_type, max_file_size_bytes)
            if doc_kind == OrganizationDocumentKind.LOGO and normalized_type not in {
                "image/jpeg",
                "image/png",
            }:
                raise ValueError("Only image/jpeg, image/png files are accepted.")
        except OverflowError as exc:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail=str(exc),
            ) from exc
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail=str(exc),
            ) from exc
        validated_docs.append((doc_kind, data, normalized_type, original_filename))

    if validated_docs and storage is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Secure document storage is not configured.",
        )

    uploaded_keys: list[str] = []
    stored_docs: list[OrganizationDocument] = []
    try:
        user = User(
            full_name=payload.concerned_person,
            email=payload.email,
            phone=payload.phone,
            password_hash=hash_password(payload.password),
        )
        db.add(user)
        db.flush()

        role = db.scalar(select(Role).where(Role.name == RoleName.ORGANIZATION.value))
        if role is None:
            role = Role(
                name=RoleName.ORGANIZATION.value,
                description=f"{RoleName.ORGANIZATION.value} platform role",
            )
            db.add(role)
            db.flush()
        db.add(UserRole(user_id=user.id, role_id=role.id))

        org = Organization(
            owner_user_id=user.id,
            organization_name=payload.organization_name,
            email=payload.email,
            phone=payload.phone,
            concerned_person=payload.concerned_person,
            address=payload.address,
            city=payload.city,
            state=payload.state,
            country=payload.country,
            pan_number=payload.pan_number,
            status=OrganizationStatus.PENDING,
            created_by_user_id=user.id,
        )
        db.add(org)
        db.flush()

        record_audit_event(
            db,
            actor_user_id=user.id,
            entity_type="user",
            entity_id=user.id,
            action="USER_REGISTERED",
            new_values={"email": user.email, "roles": [RoleName.ORGANIZATION.value]},
            context=context,
        )
        record_audit_event(
            db,
            actor_user_id=user.id,
            entity_type="organization",
            entity_id=org.id,
            action="ORGANIZATION_REGISTERED",
            new_values={
                "organization_name": org.organization_name,
                "email": org.email,
                "city": org.city,
                "state": org.state,
                "country": org.country,
                "status": org.status.value,
                "owner_user_id": str(user.id),
            },
            context=context,
        )

        if storage is not None:
            for doc_kind, data, normalized_type, original_filename in validated_docs:
                try:
                    stored = storage.store_organization_document(
                        organization_id=org.id,
                        document_id=uuid.uuid4(),
                        document_kind=doc_kind,
                        uploaded_by_user_id=user.id,
                        data=data,
                        content_type=normalized_type,
                        original_filename=original_filename,
                    )
                except OverflowError as exc:
                    raise HTTPException(
                        status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                        detail=str(exc),
                    ) from exc
                except ValueError as exc:
                    raise HTTPException(
                        status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                        detail=str(exc),
                    ) from exc
                except KYCStorageError as exc:
                    raise HTTPException(
                        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                        detail="Encrypted document storage is unavailable right now.",
                    ) from exc
                uploaded_keys.append(stored.object_key)
                db.add(stored)
                db.flush()
                stored_docs.append(stored)
                record_audit_event(
                    db,
                    actor_user_id=user.id,
                    entity_type="organization_document",
                    entity_id=stored.id,
                    action="ORGANIZATION_DOCUMENT_UPLOADED",
                    new_values={
                        "organization_id": str(org.id),
                        "document_kind": doc_kind.value,
                        "content_type": stored.content_type,
                        "size_bytes": stored.size_bytes,
                    },
                    context=context,
                )

        db.commit()
        db.refresh(org)
        for doc in stored_docs:
            db.refresh(doc)
    except Exception:
        db.rollback()
        if storage is not None:
            for key in uploaded_keys:
                try:
                    storage.delete(key)
                except KYCStorageError:
                    pass
        raise

    stored_docs.sort(key=lambda doc: doc.document_kind.value)
    return _to_org_read(org, stored_docs)


def update_organization(
    db: Session,
    *,
    organization_id: uuid.UUID,
    payload: OrganizationUpdateRequest,
    actor: User,
    context: RequestContext,
) -> OrganizationRead:
    """Update organization profile or status and log an audit trail."""
    org = db.get(Organization, organization_id)
    if org is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found.",
        )

    if payload.email is not None and payload.email != org.email:
        conflict = db.scalar(
            select(Organization.id).where(
                Organization.email == payload.email,
                Organization.id != org.id,
            )
        )
        if conflict is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An organization with this email is already registered.",
            )

    old_values = {
        "organization_name": org.organization_name,
        "email": org.email,
        "city": org.city,
        "state": org.state,
        "country": org.country,
        "status": org.status.value,
    }
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        if value is not None or field in {"pan_number", "city", "state"}:
            setattr(org, field, value)

    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="organization",
        entity_id=org.id,
        action="ORGANIZATION_UPDATED",
        old_values=old_values,
        new_values={
            "organization_name": org.organization_name,
            "email": org.email,
            "city": org.city,
            "state": org.state,
            "country": org.country,
            "status": org.status.value,
        },
        context=context,
    )
    db.commit()
    db.refresh(org)
    docs = _documents_by_org(db, [org.id]).get(org.id, [])
    reviewer_names = _reviewer_names_map(db, [org])
    return _to_org_read(org, docs, reviewer_names)


_REVIEW_ACTION_TO_STATUS: dict[OrganizationReviewAction, OrganizationStatus] = {
    OrganizationReviewAction.APPROVE: OrganizationStatus.APPROVED,
    OrganizationReviewAction.REJECT: OrganizationStatus.REJECTED,
    OrganizationReviewAction.SUSPEND: OrganizationStatus.SUSPENDED,
}


def review_organization(
    db: Session,
    *,
    organization_id: uuid.UUID,
    reviewer: User,
    action: OrganizationReviewAction,
    remarks: str | None,
    context: RequestContext,
) -> OrganizationRead:
    """Apply an admin verification decision (APPROVE/REJECT/SUSPEND) with audit logging."""
    org = db.scalar(
        select(Organization)
        .where(Organization.id == organization_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if org is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found.",
        )
    if org.owner_user_id == reviewer.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Reviewers cannot review their own organization registration.",
        )

    target_status = _REVIEW_ACTION_TO_STATUS[action]
    if org.status == target_status:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Organization is already {target_status.value}.",
        )

    old_values = {
        "status": org.status.value,
        "review_remarks": org.review_remarks,
        "reviewed_by": str(org.reviewed_by) if org.reviewed_by is not None else None,
        "reviewed_at": org.reviewed_at.isoformat() if org.reviewed_at is not None else None,
    }

    org.status = target_status
    org.review_remarks = remarks
    org.reviewed_by = reviewer.id
    org.reviewed_at = datetime.now(UTC)

    if action == OrganizationReviewAction.APPROVE and org.owner_user_id is not None:
        role = db.scalar(select(Role).where(Role.name == RoleName.ORGANIZATION.value))
        if role is None:
            role = Role(
                name=RoleName.ORGANIZATION.value,
                description=f"{RoleName.ORGANIZATION.value} platform role",
            )
            db.add(role)
            db.flush()
        has_role = db.scalar(
            select(UserRole.id).where(
                UserRole.user_id == org.owner_user_id,
                UserRole.role_id == role.id,
            )
        )
        if has_role is None:
            db.add(UserRole(user_id=org.owner_user_id, role_id=role.id))

    record_audit_event(
        db,
        actor_user_id=reviewer.id,
        entity_type="organization",
        entity_id=org.id,
        action=f"ORGANIZATION_REVIEW_{action.value}",
        old_values=old_values,
        new_values={
            "status": org.status.value,
            "review_remarks": org.review_remarks,
            "reviewed_by": str(reviewer.id),
            "reviewed_at": org.reviewed_at.isoformat(),
        },
        context=context,
    )
    db.commit()
    db.refresh(org)
    docs = _documents_by_org(db, [org.id]).get(org.id, [])
    return _to_org_read(org, docs, {reviewer.id: reviewer.full_name})


def upload_organization_document(
    db: Session,
    *,
    organization_id: uuid.UUID,
    document_kind: OrganizationDocumentKind,
    data: bytes,
    content_type: str,
    original_filename: str | None,
    actor: User,
    storage: KYCObjectStorage,
    context: RequestContext,
) -> OrganizationDocumentRead:
    """Encrypt and store an organization's certificate, logo, or PAN card in Supabase."""
    org = db.get(Organization, organization_id)
    if org is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found.",
        )

    existing_doc = db.scalar(
        select(OrganizationDocument).where(
            OrganizationDocument.organization_id == org.id,
            OrganizationDocument.document_kind == document_kind,
        )
    )
    previous_object_key = existing_doc.object_key if existing_doc is not None else None

    new_doc_id = uuid.uuid4()
    try:
        stored = storage.store_organization_document(
            organization_id=org.id,
            document_id=new_doc_id,
            document_kind=document_kind,
            uploaded_by_user_id=actor.id,
            data=data,
            content_type=content_type,
            original_filename=original_filename,
        )
    except OverflowError as exc:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=str(exc),
        ) from exc
    except KYCStorageError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Encrypted document storage is unavailable right now.",
        ) from exc

    try:
        if existing_doc is not None:
            db.delete(existing_doc)
            db.flush()
        db.add(stored)
        record_audit_event(
            db,
            actor_user_id=actor.id,
            entity_type="organization_document",
            entity_id=stored.id,
            action="ORGANIZATION_DOCUMENT_UPLOADED",
            new_values={
                "organization_id": str(org.id),
                "document_kind": document_kind.value,
                "content_type": stored.content_type,
                "size_bytes": stored.size_bytes,
            },
            context=context,
        )
        db.commit()
        db.refresh(stored)
    except Exception:
        db.rollback()
        try:
            storage.delete(stored.object_key)
        except KYCStorageError:
            pass
        raise

    if previous_object_key is not None:
        try:
            storage.delete(previous_object_key)
        except KYCStorageError:
            pass

    return OrganizationDocumentRead.model_validate(stored)


def download_organization_document(
    db: Session,
    *,
    organization_id: uuid.UUID,
    document_kind: OrganizationDocumentKind,
    actor: User,
    storage: KYCObjectStorage,
    context: RequestContext,
) -> tuple[bytes, OrganizationDocument]:
    """Decrypt and retrieve an organization document with audit logging."""
    org = db.get(Organization, organization_id)
    if org is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found.",
        )

    doc = db.scalar(
        select(OrganizationDocument).where(
            OrganizationDocument.organization_id == org.id,
            OrganizationDocument.document_kind == document_kind,
        )
    )
    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No {document_kind.value} document uploaded for this organization.",
        )

    try:
        plaintext = storage.retrieve_organization_document(doc)
    except KYCStorageError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Could not retrieve or decrypt the organization document.",
        ) from exc

    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="organization_document",
        entity_id=doc.id,
        action="ORGANIZATION_DOCUMENT_ACCESSED",
        new_values={
            "organization_id": str(org.id),
            "document_kind": document_kind.value,
        },
        context=context,
    )
    db.commit()
    return plaintext, doc
