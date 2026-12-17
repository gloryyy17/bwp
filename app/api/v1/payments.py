"""Payment attempts, signed webhooks, ledger, refunds, settlements, and mandates API."""

import uuid

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response, status
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import (
    get_current_user,
    get_request_context,
    get_user_roles,
    require_kyc_approved,
    require_roles,
)
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.security import verify_webhook_signature
from app.models.ledger import LedgerEntryType
from app.models.payment import (
    PaymentProvider,
    ProviderSettlement,
    ReconciliationRecord,
    RecurringMandate,
)
from app.models.user import User
from app.schemas.payment import (
    LedgerAdjustmentCreateRequest,
    LedgerEntryRead,
    PaymentAttemptCreateRequest,
    PaymentAttemptRead,
    ProviderSettlementCreateRequest,
    ProviderSettlementRead,
    ReconciliationCreateRequest,
    ReconciliationRecordRead,
    RecurringMandateCreateRequest,
    RecurringMandateRead,
    RecurringMandateStatusUpdateRequest,
    RefundCreateRequest,
    RefundRead,
    WebhookPaymentEventRequest,
    WebhookProcessResponse,
)
from app.services.audit import RequestContext, record_audit_event
from app.services.certificate import (
    create_donation_certificate_pdf,
    create_donation_receipt_pdf,
)
from app.services.ledger import list_ledger_entries, post_adjustment_entry
from app.services.payment import (
    create_payment_attempt,
    create_provider_settlement,
    create_reconciliation_record,
    create_recurring_mandate,
    create_refund,
    process_payment_webhook,
    update_recurring_mandate_status,
)
from app.services.payment_documents import get_verified_donation_document

router = APIRouter(prefix="/payments", tags=["Payments & Ledger"])


@router.post(
    "/attempts",
    response_model=PaymentAttemptRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a gateway payment attempt for a donation intent",
)
def initiate_payment_attempt(
    payload: PaymentAttemptCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    context: RequestContext = Depends(get_request_context),
) -> PaymentAttemptRead:
    """Create a PaymentAttempt order without moving money directly."""
    roles = set(get_user_roles(db, current_user.id))
    is_admin = bool(roles & {"ADMIN", "SUPER_ADMIN"})
    attempt = create_payment_attempt(
        db,
        donation_intent_id=payload.donation_intent_id,
        provider=payload.provider,
        actor=current_user,
        is_admin=is_admin,
        settings=settings,
        context=context,
    )
    return PaymentAttemptRead.model_validate(attempt)


@router.post(
    "/webhooks/{provider}",
    response_model=WebhookProcessResponse,
    summary="Verify HMAC-signed gateway webhook and post verified payment + ledger entry",
)
async def handle_payment_webhook(
    provider: PaymentProvider,
    request: Request,
    x_webhook_signature: str | None = Header(default=None, alias="X-Webhook-Signature"),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    context: RequestContext = Depends(get_request_context),
) -> WebhookProcessResponse:
    """Verify webhook signature in constant time and idempotently credit ledger."""
    raw_body = await request.body()
    if settings.PAYMENT_WEBHOOK_SECRET is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Payment webhook secret is not configured.",
        )
    secret = settings.PAYMENT_WEBHOOK_SECRET.get_secret_value()
    if not verify_webhook_signature(raw_body, x_webhook_signature, secret):
        record_audit_event(
            db,
            actor_user_id=None,
            entity_type="payment_webhook",
            entity_id=provider.value,
            action="PAYMENT_WEBHOOK_INVALID_SIGNATURE",
            context=context,
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid payment webhook signature.",
        )

    try:
        event_payload = WebhookPaymentEventRequest.model_validate_json(raw_body)
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Invalid webhook event payload.",
        ) from exc

    attempt, verified, ledger_entry, is_replay = process_payment_webhook(
        db,
        provider=provider,
        payload=event_payload,
        context=context,
    )
    return WebhookProcessResponse(
        status=attempt.status,
        idempotent_replay=is_replay,
        payment_attempt_id=attempt.id,
        verified_payment_id=verified.id if verified else None,
        ledger_entry_id=ledger_entry.id if ledger_entry else None,
    )


@router.get(
    "/attempts/{payment_attempt_id}/certificate.pdf",
    summary="Download a donation acknowledgement for a verified payment",
    responses={200: {"content": {"application/pdf": {}}}},
)
def download_donation_certificate(
    payment_attempt_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Generate a certificate only for verified donations that have not been refunded."""
    donation = get_verified_donation_document(
        db,
        payment_attempt_id=payment_attempt_id,
        viewer=current_user,
    )
    pdf = create_donation_certificate_pdf(
        certificate_id=f"BWP-{donation.verified_payment_id.hex[:16].upper()}",
        donor_name=donation.donor_name,
        amount_paise=donation.amount_paise,
        currency=donation.currency,
        verified_at=donation.verified_at.isoformat(),
        verification_reference=donation.verification_reference,
        cause_allocations=donation.cause_allocations,
    )
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="BWP-donation-certificate-{donation.payment_attempt_id}.pdf"'
            )
        },
    )


@router.get(
    "/attempts/{payment_attempt_id}/receipt.pdf",
    summary="Download a standard receipt for a verified donation",
    responses={200: {"content": {"application/pdf": {}}}},
)
def download_donation_receipt(
    payment_attempt_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Generate a standard, non-tax donation receipt for a verified payment."""
    donation = get_verified_donation_document(
        db,
        payment_attempt_id=payment_attempt_id,
        viewer=current_user,
    )
    pdf = create_donation_receipt_pdf(
        receipt_number=f"BWP-REC-{donation.verified_payment_id.hex[:16].upper()}",
        donor_name=donation.donor_name,
        amount_paise=donation.amount_paise,
        currency=donation.currency,
        received_at=donation.verified_at.isoformat(),
        payment_method=donation.payment_method,
        payment_reference=donation.verification_reference,
        cause_allocations=donation.cause_allocations,
    )
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="BWP-donation-receipt-{donation.payment_attempt_id}.pdf"'
            )
        },
    )


@router.get(
    "/ledger",
    response_model=list[LedgerEntryRead],
    summary="Read append-only financial ledger entries (Admin only)",
)
def read_ledger(
    donation_intent_id: uuid.UUID | None = Query(default=None),
    entry_type: LedgerEntryType | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
) -> list[LedgerEntryRead]:
    """Read immutable ledger entries (append-only; no update or delete endpoints exist)."""
    entries = list_ledger_entries(
        db,
        donation_intent_id=donation_intent_id,
        entry_type=entry_type,
        limit=limit,
        offset=offset,
    )
    return [LedgerEntryRead.model_validate(entry) for entry in entries]


@router.post(
    "/ledger/adjustments",
    response_model=LedgerEntryRead,
    status_code=status.HTTP_201_CREATED,
    summary="Append a documented ADJUSTMENT entry to the ledger (Admin only)",
)
def create_ledger_adjustment(
    payload: LedgerAdjustmentCreateRequest,
    admin_user: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
) -> LedgerEntryRead:
    """Append an ADJUSTMENT entry with a mandatory reason."""
    entry = post_adjustment_entry(
        db,
        donation_intent_id=payload.donation_intent_id,
        payment_attempt_id=payload.payment_attempt_id,
        amount_paise=payload.amount_paise,
        reference=payload.reference,
        reason=payload.adjustment_reason,
        admin_user=admin_user,
        context=context,
    )
    return LedgerEntryRead.model_validate(entry)


@router.post(
    "/refunds",
    response_model=RefundRead,
    status_code=status.HTTP_201_CREATED,
    summary="Process a payment refund and post REVERSAL ledger entry (Admin only)",
)
def issue_refund(
    payload: RefundCreateRequest,
    admin_user: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
) -> RefundRead:
    """Record a refund against a verified payment and append a ledger reversal."""
    refund = create_refund(
        db,
        payment_attempt_id=payload.payment_attempt_id,
        amount_paise=payload.amount_paise,
        reason=payload.reason,
        admin_user=admin_user,
        context=context,
    )
    return RefundRead.model_validate(refund)


@router.post(
    "/settlements",
    response_model=ProviderSettlementRead,
    status_code=status.HTTP_201_CREATED,
    summary="Record a provider settlement batch (Admin only)",
)
def record_settlement(
    payload: ProviderSettlementCreateRequest,
    admin_user: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
) -> ProviderSettlementRead:
    """Create a provider settlement record validating gross - fees = net."""
    settlement = create_provider_settlement(
        db,
        payload=payload,
        admin_user=admin_user,
        context=context,
    )
    return ProviderSettlementRead.model_validate(settlement)


@router.get(
    "/settlements",
    response_model=list[ProviderSettlementRead],
    summary="List provider settlement batches (Admin only)",
)
def list_settlements(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
) -> list[ProviderSettlementRead]:
    """List recorded provider settlements."""
    items = list(
        db.scalars(
            select(ProviderSettlement)
            .order_by(ProviderSettlement.settlement_date.desc())
            .offset(offset)
            .limit(limit)
        ).all()
    )
    return [ProviderSettlementRead.model_validate(item) for item in items]


@router.post(
    "/reconciliations",
    response_model=ReconciliationRecordRead,
    status_code=status.HTTP_201_CREATED,
    summary="Reconcile a payment attempt against a settlement batch (Admin only)",
)
def reconcile_payment(
    payload: ReconciliationCreateRequest,
    admin_user: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
) -> ReconciliationRecordRead:
    """Record payment reconciliation difference and status."""
    record = create_reconciliation_record(
        db,
        payload=payload,
        admin_user=admin_user,
        context=context,
    )
    return ReconciliationRecordRead.model_validate(record)


@router.get(
    "/reconciliations",
    response_model=list[ReconciliationRecordRead],
    summary="List reconciliation records (Admin only)",
)
def list_reconciliations(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
) -> list[ReconciliationRecordRead]:
    """List reconciliation results."""
    items = list(
        db.scalars(
            select(ReconciliationRecord)
            .order_by(ReconciliationRecord.reconciled_at.desc())
            .offset(offset)
            .limit(limit)
        ).all()
    )
    return [ReconciliationRecordRead.model_validate(item) for item in items]


@router.post(
    "/mandates",
    response_model=RecurringMandateRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a recurring donation mandate (KYC approved required)",
)
def create_mandate(
    payload: RecurringMandateCreateRequest,
    donor: User = Depends(require_kyc_approved),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    context: RequestContext = Depends(get_request_context),
) -> RecurringMandateRead:
    """Create a recurring donation mandate for the authenticated donor."""
    mandate = create_recurring_mandate(
        db,
        donor=donor,
        payload=payload,
        settings=settings,
        context=context,
    )
    return RecurringMandateRead.model_validate(mandate)


@router.get(
    "/mandates",
    response_model=list[RecurringMandateRead],
    summary="List recurring donation mandates",
)
def list_mandates(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[RecurringMandateRead]:
    """List recurring mandates belonging to the caller (or all for admins)."""
    roles = set(get_user_roles(db, current_user.id))
    is_admin = bool(roles & {"ADMIN", "SUPER_ADMIN"})
    stmt = select(RecurringMandate)
    if not is_admin:
        stmt = stmt.where(RecurringMandate.user_id == current_user.id)
    stmt = stmt.order_by(RecurringMandate.created_at.desc()).offset(offset).limit(limit)
    items = list(db.scalars(stmt).all())
    return [RecurringMandateRead.model_validate(item) for item in items]


@router.patch(
    "/mandates/{mandate_id}",
    response_model=RecurringMandateRead,
    summary="Activate, pause, or cancel a recurring donation mandate",
)
def patch_mandate_status(
    mandate_id: uuid.UUID,
    payload: RecurringMandateStatusUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
) -> RecurringMandateRead:
    """Update recurring mandate operational status."""
    roles = set(get_user_roles(db, current_user.id))
    is_admin = bool(roles & {"ADMIN", "SUPER_ADMIN"})
    mandate = update_recurring_mandate_status(
        db,
        mandate_id=mandate_id,
        new_status=payload.status,
        actor=current_user,
        is_admin=is_admin,
        context=context,
    )
    return RecurringMandateRead.model_validate(mandate)
