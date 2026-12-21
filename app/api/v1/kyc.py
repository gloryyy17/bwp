"""KYC submission and review API endpoints."""

import uuid
from collections.abc import AsyncIterator
from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile as StarletteUploadFile
from starlette.formparsers import MultiPartException, MultiPartParser

from app.api.deps import get_current_user, get_request_context, get_user_roles, require_roles
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.models.kyc import KYCDocument, KYCDocumentType, KYCReviewEvent, KYCSubmission
from app.models.user import KYCStatus, User
from app.schemas.kyc import (
    KYCQueueItemRead,
    KYCReviewDecisionRequest,
    KYCReviewDecisionResponse,
    KYCReviewEventRead,
    KYCStatusResponse,
    KYCSubmissionCreate,
    KYCSubmissionRead,
    KYCSubmissionReviewRead,
)
from app.services.audit import RequestContext, record_audit_event
from app.services.kyc import (
    get_user_kyc_overview,
    review_kyc_submission,
    submit_kyc_document,
    submit_kyc_document_file,
)
from app.services.kyc_storage import KYCObjectStorage, KYCStorageError, validate_document

router = APIRouter(prefix="/kyc", tags=["KYC"])

_DOCUMENT_EXTENSIONS = {
    "application/pdf": "pdf",
    "image/jpeg": "jpg",
    "image/png": "png",
}
_MULTIPART_OVERHEAD_BYTES = 64 * 1024


class _KYCUploadTooLarge(MultiPartException):
    """Signal the bounded multipart stream while retaining parser cleanup behavior."""


@lru_cache(maxsize=1)
def _configured_kyc_storage() -> KYCObjectStorage:
    return KYCObjectStorage.from_settings(get_settings())


def get_kyc_storage() -> KYCObjectStorage:
    try:
        return _configured_kyc_storage()
    except KYCStorageError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Secure KYC document storage is not configured.",
        ) from exc


def require_kyc_document_reviewer(
    submission_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
) -> User:
    """Require SUPER_ADMIN and audit authenticated attempts by other roles."""
    if "SUPER_ADMIN" not in get_user_roles(db, current_user.id):
        record_audit_event(
            db,
            actor_user_id=current_user.id,
            entity_type="kyc_submission",
            entity_id=submission_id,
            action="KYC_DOCUMENT_ACCESS_DENIED",
            new_values={"reason": "insufficient_role"},
            context=context,
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions for this operation.",
        )
    return current_user


async def _read_upload_body(
    request: Request,
    max_size: int,
) -> tuple[bytes, str, KYCDocumentType | None]:
    content_length_header = request.headers.get("content-length")
    content_length: int | None = None
    if content_length_header is not None:
        try:
            content_length = int(content_length_header)
            if content_length < 0:
                raise ValueError
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid Content-Length header.",
            ) from exc

    request_content_type = request.headers.get("content-type", "")
    media_type = request_content_type.split(";", maxsplit=1)[0].strip().lower()
    if media_type == "multipart/form-data":
        max_request_size = max_size + _MULTIPART_OVERHEAD_BYTES
        if content_length is not None and content_length > max_request_size:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="KYC document exceeds the configured size limit.",
            )

        async def bounded_stream() -> AsyncIterator[bytes]:
            total_size = 0
            async for chunk in request.stream():
                total_size += len(chunk)
                if total_size > max_request_size:
                    raise _KYCUploadTooLarge("KYC multipart request exceeds the size limit.")
                yield chunk

        parser = MultiPartParser(
            request.headers,
            bounded_stream(),
            max_files=1,
            max_fields=1,
            max_part_size=16 * 1024,
        )
        # The bounded request stream keeps this spool in memory instead of plaintext disk.
        parser.spool_max_size = max_request_size
        try:
            form = await parser.parse()
        except _KYCUploadTooLarge as exc:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="KYC document exceeds the configured size limit.",
            ) from exc
        except MultiPartException as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid multipart KYC upload.",
            ) from exc

        try:
            if set(form.keys()) - {"file", "document_type"}:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail="Multipart KYC upload contains unsupported fields.",
                )
            files = form.getlist("file")
            if len(files) != 1 or not isinstance(files[0], StarletteUploadFile):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail="A single KYC document file is required.",
                )
            file = files[0]
            form_document_type_value = form.get("document_type")
            if form_document_type_value is not None and not isinstance(
                form_document_type_value, str
            ):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail="Invalid KYC document type.",
                )
            try:
                form_document_type = (
                    KYCDocumentType(form_document_type_value)
                    if form_document_type_value is not None
                    else None
                )
            except ValueError as exc:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail="Invalid KYC document type.",
                ) from exc

            data = await file.read(max_size + 1)
            if len(data) > max_size:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail="KYC document exceeds the configured size limit.",
                )
            return data, file.content_type or "application/octet-stream", form_document_type
        finally:
            await form.close()

    if content_length is not None and content_length > max_size:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="KYC document exceeds the configured size limit.",
        )

    chunks: list[bytes] = []
    total_size = 0
    async for chunk in request.stream():
        total_size += len(chunk)
        if total_size > max_size:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="KYC document exceeds the configured size limit.",
            )
        chunks.append(chunk)
    return b"".join(chunks), media_type, None


def _admin_submission_read(db: Session, submission: KYCSubmission) -> KYCSubmissionRead:
    secure_document_id = db.scalar(
        select(KYCDocument.id).where(KYCDocument.submission_id == submission.id)
    )
    return KYCSubmissionRead.model_validate(submission).model_copy(
        update={
            "document_reference": (
                str(secure_document_id) if secure_document_id else "LEGACY_REFERENCE_REDACTED"
            )
        }
    )


@router.post(
    "/submissions",
    response_model=KYCSubmissionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Legacy: submit a KYC document reference without uploading file bytes",
)
def create_kyc_submission(
    payload: KYCSubmissionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
) -> KYCSubmissionRead:
    """Submit a private KYC document reference and mark status as SUBMITTED."""
    submission = submit_kyc_document(
        db,
        user=current_user,
        document_type=payload.document_type,
        document_reference=payload.document_reference,
        context=context,
    )
    return KYCSubmissionRead.model_validate(submission)


@router.post(
    "/submissions/upload",
    response_model=KYCSubmissionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Upload an encrypted KYC document and submit it for review",
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "multipart/form-data": {
                    "schema": {
                        "type": "object",
                        "required": ["file"],
                        "properties": {
                            "file": {"type": "string", "format": "binary"},
                            "document_type": {"type": "string"},
                        },
                    }
                },
                "application/octet-stream": {"schema": {"type": "string", "format": "binary"}},
            },
        }
    },
)
async def upload_kyc_submission(
    request: Request,
    document_type: KYCDocumentType | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
    storage: KYCObjectStorage = Depends(get_kyc_storage),
    settings: Settings = Depends(get_settings),
) -> KYCSubmissionRead:
    """Validate, envelope-encrypt, and store a document without writing plaintext to disk."""
    data, declared_type, form_document_type = await _read_upload_body(
        request,
        settings.KYC_MAX_FILE_SIZE_BYTES,
    )
    if (
        document_type is not None
        and form_document_type is not None
        and document_type != form_document_type
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="KYC document type values do not match.",
        )
    effective_document_type = document_type or form_document_type
    if effective_document_type is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="KYC document type is required.",
        )
    try:
        content_type = validate_document(
            data,
            declared_type,
            settings.KYC_MAX_FILE_SIZE_BYTES,
        )
    except OverflowError as exc:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="KYC document exceeds the configured size limit.",
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=str(exc),
        ) from exc

    try:
        submission = await run_in_threadpool(
            submit_kyc_document_file,
            db,
            user=current_user,
            document_type=effective_document_type,
            data=data,
            content_type=content_type,
            storage=storage,
            context=context,
        )
    except KYCStorageError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="KYC document storage is unavailable.",
        ) from exc
    return KYCSubmissionRead.model_validate(submission)


@router.get(
    "/status",
    response_model=KYCStatusResponse,
    summary="Get authenticated user's KYC status and submission history",
)
def get_my_kyc_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> KYCStatusResponse:
    """Return caller's KYC status, submissions, and review events."""
    submissions, review_events = get_user_kyc_overview(db, user=current_user)
    return KYCStatusResponse(
        kyc_status=current_user.kyc_status,
        submissions=[KYCSubmissionRead.model_validate(s) for s in submissions],
        review_events=[KYCReviewEventRead.model_validate(e) for e in review_events],
    )


@router.get(
    "/queue",
    response_model=list[KYCQueueItemRead],
    summary="List KYC submissions awaiting review (Super Admin only)",
)
def get_kyc_review_queue(
    status_filter: KYCStatus = Query(default=KYCStatus.SUBMITTED),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(require_roles("SUPER_ADMIN")),
    db: Session = Depends(get_db),
) -> list[KYCQueueItemRead]:
    """Return KYC submissions filtered by status for reviewer workflow."""
    rows = db.execute(
        select(KYCSubmission, User)
        .join(User, User.id == KYCSubmission.user_id)
        .where(KYCSubmission.status == status_filter)
        .order_by(KYCSubmission.submitted_at.desc())
        .offset(offset)
        .limit(limit)
    ).all()
    return [
        KYCQueueItemRead(
            submission_id=submission.id,
            user_id=user.id,
            user_full_name=user.full_name,
            user_email=user.email,
            document_type=submission.document_type,
            status=submission.status,
            submitted_at=submission.submitted_at,
        )
        for submission, user in rows
    ]


@router.get(
    "/submissions/{submission_id}",
    response_model=KYCSubmissionReviewRead,
    summary="Get a KYC submission for Super Admin review",
)
def get_kyc_submission_review(
    submission_id: uuid.UUID,
    _: User = Depends(require_roles("SUPER_ADMIN")),
    db: Session = Depends(get_db),
) -> KYCSubmissionReviewRead:
    """Return submission metadata and review history without exposing a public file URL."""
    submission = db.get(KYCSubmission, submission_id)
    if submission is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="KYC submission not found.",
        )
    user = db.get(User, submission.user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="KYC applicant not found.",
        )
    review_history = list(
        db.scalars(
            select(KYCReviewEvent)
            .where(KYCReviewEvent.submission_id == submission.id)
            .order_by(KYCReviewEvent.created_at.asc())
        ).all()
    )
    submission_read = _admin_submission_read(db, submission)
    return KYCSubmissionReviewRead(
        submission_id=submission.id,
        user_id=user.id,
        user_full_name=user.full_name,
        user_email=user.email,
        user_kyc_status=user.kyc_status,
        document_type=submission.document_type,
        document_reference=submission_read.document_reference,
        status=submission.status,
        submitted_at=submission.submitted_at,
        reviewed_at=submission.reviewed_at,
        review_history=[KYCReviewEventRead.model_validate(event) for event in review_history],
    )


@router.get(
    "/submissions/{submission_id}/document",
    response_class=Response,
    summary="Download a securely stored KYC document (Super Admin only)",
)
def download_kyc_document(
    submission_id: uuid.UUID,
    reviewer: User = Depends(require_kyc_document_reviewer),
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
    storage: KYCObjectStorage = Depends(get_kyc_storage),
) -> Response:
    """Authorize, decrypt, audit, and return a non-cacheable KYC document."""
    submission = db.get(KYCSubmission, submission_id)
    if submission is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="KYC submission not found.",
        )
    document = db.scalar(select(KYCDocument).where(KYCDocument.submission_id == submission.id))
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No securely stored document exists for this submission.",
        )
    try:
        data = storage.retrieve(document)
    except KYCStorageError as exc:
        record_audit_event(
            db,
            actor_user_id=reviewer.id,
            entity_type="kyc_document",
            entity_id=document.id,
            action="KYC_DOCUMENT_ACCESS_FAILED",
            new_values={"submission_id": str(submission.id), "reason": "storage_error"},
            context=context,
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="KYC document storage is unavailable.",
        ) from exc

    record_audit_event(
        db,
        actor_user_id=reviewer.id,
        entity_type="kyc_document",
        entity_id=document.id,
        action="KYC_DOCUMENT_ACCESSED",
        new_values={"submission_id": str(submission.id), "access": "allowed"},
        context=context,
    )
    db.commit()
    return Response(
        content=data,
        media_type=document.content_type,
        headers={
            "Cache-Control": "private, no-store, max-age=0",
            "Pragma": "no-cache",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "sandbox; default-src 'none'",
            "Content-Disposition": (
                f'attachment; filename="kyc-document.{_DOCUMENT_EXTENSIONS[document.content_type]}"'
            ),
            "Referrer-Policy": "no-referrer",
        },
    )


@router.post(
    "/submissions/{submission_id}/review",
    response_model=KYCReviewDecisionResponse,
    summary="Approve, reject, or request correction on a KYC submission",
)
def decide_kyc_submission(
    submission_id: uuid.UUID,
    payload: KYCReviewDecisionRequest,
    reviewer: User = Depends(require_roles("SUPER_ADMIN")),
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
) -> KYCReviewDecisionResponse:
    """Record a reviewer decision, update user KYC status, and log audit trail."""
    submission, review_event = review_kyc_submission(
        db,
        submission_id=submission_id,
        reviewer=reviewer,
        action=payload.action,
        remarks=payload.remarks,
        context=context,
    )
    return KYCReviewDecisionResponse(
        submission=_admin_submission_read(db, submission),
        review_event=KYCReviewEventRead.model_validate(review_event),
    )
