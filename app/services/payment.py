"""Payment attempts, webhook verification, refunds, settlements, reconciliation, and mandates."""

import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import utc_now
from app.models.donation import DonationIntent, DonationIntentStatus
from app.models.ledger import LedgerEntry, LedgerEntryType
from app.models.payment import (
    MandateStatus,
    PaymentAttempt,
    PaymentAttemptStatus,
    PaymentProvider,
    ProviderSettlement,
    ReconciliationRecord,
    ReconciliationStatus,
    RecurringMandate,
    Refund,
    RefundStatus,
    VerifiedPayment,
)
from app.models.user import User
from app.schemas.payment import (
    ProviderSettlementCreateRequest,
    ReconciliationCreateRequest,
    RecurringMandateCreateRequest,
    WebhookPaymentEventRequest,
)
from app.services.audit import RequestContext, record_audit_event
from app.services.ledger import post_credit_entry, post_reversal_entry


def create_payment_attempt(
    db: Session,
    *,
    donation_intent_id: uuid.UUID,
    provider: PaymentProvider,
    actor: User,
    is_admin: bool,
    settings: Settings,
    context: RequestContext,
) -> PaymentAttempt:
    """Create a PaymentAttempt order for an unpaid DonationIntent."""
    if provider == PaymentProvider.MOCK and (
        not settings.MOCK_MODE or settings.ENVIRONMENT == "production"
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="MOCK payment provider is disabled unless MOCK_MODE=true in non-production.",
        )

    intent = db.get(DonationIntent, donation_intent_id)
    if intent is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Donation intent not found.",
        )
    if intent.user_id != actor.id and not is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to initiate payment for this intent.",
        )
    if intent.status in (
        DonationIntentStatus.PAID,
        DonationIntentStatus.REFUNDED,
        DonationIntentStatus.CANCELLED,
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot initiate payment for intent in status {intent.status.value}.",
        )

    provider_order_id = f"order_{provider.value.lower()}_{uuid.uuid4().hex[:16]}"
    attempt = PaymentAttempt(
        donation_intent_id=intent.id,
        provider=provider,
        provider_order_id=provider_order_id,
        amount_paise=intent.amount_paise,
        status=PaymentAttemptStatus.INITIATED,
    )
    intent.status = DonationIntentStatus.PENDING_PAYMENT
    db.add(attempt)
    db.flush()

    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="payment_attempt",
        entity_id=attempt.id,
        action="PAYMENT_ATTEMPT_CREATED",
        new_values={
            "donation_intent_id": str(intent.id),
            "provider": provider.value,
            "provider_order_id": provider_order_id,
            "amount_paise": attempt.amount_paise,
        },
        context=context,
    )
    db.commit()
    db.refresh(attempt)
    return attempt


def process_payment_webhook(
    db: Session,
    *,
    provider: PaymentProvider,
    payload: WebhookPaymentEventRequest,
    context: RequestContext,
) -> tuple[PaymentAttempt, VerifiedPayment | None, LedgerEntry | None, bool]:
    """Verify and idempotently process a signed payment webhook event."""
    attempt = db.scalar(
        select(PaymentAttempt).where(
            PaymentAttempt.provider == provider,
            PaymentAttempt.provider_order_id == payload.provider_order_id,
        )
    )
    if attempt is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment attempt not found for provider order ID.",
        )

    existing_verified = db.scalar(
        select(VerifiedPayment).where(
            (VerifiedPayment.payment_attempt_id == attempt.id)
            | (VerifiedPayment.provider_payment_id == payload.provider_payment_id)
        )
    )
    if existing_verified is not None:
        existing_credit = db.scalar(
            select(LedgerEntry).where(
                LedgerEntry.payment_attempt_id == attempt.id,
                LedgerEntry.entry_type == LedgerEntryType.CREDIT,
            )
        )
        return attempt, existing_verified, existing_credit, True

    intent = db.get(DonationIntent, attempt.donation_intent_id)
    if intent is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Associated donation intent not found.",
        )

    if payload.event_status == "FAILED":
        attempt.status = PaymentAttemptStatus.FAILED
        attempt.failure_reason = payload.failure_reason or "Gateway reported payment failure"
        if intent.status not in (DonationIntentStatus.PAID, DonationIntentStatus.REFUNDED):
            intent.status = DonationIntentStatus.FAILED
        record_audit_event(
            db,
            actor_user_id=None,
            entity_type="payment_attempt",
            entity_id=attempt.id,
            action="PAYMENT_WEBHOOK_FAILED",
            new_values={
                "provider": provider.value,
                "provider_order_id": payload.provider_order_id,
                "failure_reason": attempt.failure_reason,
            },
            context=context,
        )
        db.commit()
        db.refresh(attempt)
        return attempt, None, None, False

    if payload.amount_paise != attempt.amount_paise:
        attempt.status = PaymentAttemptStatus.FAILED
        attempt.failure_reason = "Verified amount mismatch"
        record_audit_event(
            db,
            actor_user_id=None,
            entity_type="payment_attempt",
            entity_id=attempt.id,
            action="PAYMENT_AMOUNT_MISMATCH",
            new_values={
                "expected_paise": attempt.amount_paise,
                "received_paise": payload.amount_paise,
            },
            context=context,
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Payment amount mismatch.",
        )

    attempt.status = PaymentAttemptStatus.SUCCEEDED
    attempt.provider_payment_id = payload.provider_payment_id
    intent.status = DonationIntentStatus.PAID

    verification_ref = (
        payload.verification_reference or f"vref_{provider.value.lower()}_{attempt.id.hex[:16]}"
    )
    verified = VerifiedPayment(
        payment_attempt_id=attempt.id,
        provider_payment_id=payload.provider_payment_id,
        verified_amount_paise=payload.amount_paise,
        verification_reference=verification_ref,
    )
    db.add(verified)
    db.flush()

    ledger_entry = post_credit_entry(
        db,
        donation_intent_id=intent.id,
        payment_attempt_id=attempt.id,
        amount_paise=payload.amount_paise,
        reference=f"credit:{attempt.id}",
    )

    record_audit_event(
        db,
        actor_user_id=None,
        entity_type="verified_payment",
        entity_id=verified.id,
        action="PAYMENT_VERIFIED_AND_CREDITED",
        new_values={
            "payment_attempt_id": str(attempt.id),
            "ledger_entry_id": str(ledger_entry.id),
            "verified_amount_paise": verified.verified_amount_paise,
        },
        context=context,
    )
    db.commit()
    db.refresh(attempt)
    db.refresh(verified)
    db.refresh(ledger_entry)
    return attempt, verified, ledger_entry, False


def create_refund(
    db: Session,
    *,
    payment_attempt_id: uuid.UUID,
    amount_paise: int,
    reason: str,
    admin_user: User,
    context: RequestContext,
) -> Refund:
    """Create a refund and post an append-only REVERSAL ledger entry."""
    attempt = db.get(PaymentAttempt, payment_attempt_id)
    if attempt is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment attempt not found.",
        )
    if attempt.status not in (PaymentAttemptStatus.SUCCEEDED, PaymentAttemptStatus.REFUNDED):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only SUCCEEDED payment attempts can be refunded.",
        )

    verified = db.scalar(
        select(VerifiedPayment).where(VerifiedPayment.payment_attempt_id == attempt.id)
    )
    if verified is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot refund a payment attempt without a VerifiedPayment record.",
        )

    already_refunded = (
        db.scalar(
            select(func.coalesce(func.sum(Refund.amount_paise), 0)).where(
                Refund.payment_attempt_id == attempt.id,
                Refund.status.in_(
                    [RefundStatus.REQUESTED, RefundStatus.PROCESSING, RefundStatus.SUCCEEDED]
                ),
            )
        )
        or 0
    )
    if int(already_refunded) + amount_paise > verified.verified_amount_paise:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Refund amount exceeds remaining refundable verified payment amount.",
        )

    original_credit = db.scalar(
        select(LedgerEntry).where(
            LedgerEntry.payment_attempt_id == attempt.id,
            LedgerEntry.entry_type == LedgerEntryType.CREDIT,
        )
    )
    if original_credit is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Original CREDIT ledger entry not found for reversal.",
        )

    now = utc_now()
    refund = Refund(
        payment_attempt_id=attempt.id,
        amount_paise=amount_paise,
        reason=reason.strip(),
        status=RefundStatus.SUCCEEDED,
        provider_refund_id=f"rfnd_{attempt.provider.value.lower()}_{uuid.uuid4().hex[:14]}",
        created_at=now,
        completed_at=now,
    )
    db.add(refund)
    db.flush()

    reversal = post_reversal_entry(
        db,
        original_entry=original_credit,
        payment_attempt_id=attempt.id,
        amount_paise=amount_paise,
        reference=f"reversal:{refund.id}",
        reason=reason.strip(),
    )

    if int(already_refunded) + amount_paise == verified.verified_amount_paise:
        attempt.status = PaymentAttemptStatus.REFUNDED
        intent = db.get(DonationIntent, attempt.donation_intent_id)
        if intent is not None:
            intent.status = DonationIntentStatus.REFUNDED

    record_audit_event(
        db,
        actor_user_id=admin_user.id,
        entity_type="refund",
        entity_id=refund.id,
        action="REFUND_PROCESSED",
        new_values={
            "payment_attempt_id": str(attempt.id),
            "amount_paise": amount_paise,
            "reversal_ledger_entry_id": str(reversal.id),
            "reason": refund.reason,
        },
        context=context,
    )
    db.commit()
    db.refresh(refund)
    return refund


def create_provider_settlement(
    db: Session,
    *,
    payload: ProviderSettlementCreateRequest,
    admin_user: User,
    context: RequestContext,
) -> ProviderSettlement:
    """Record a unique provider settlement batch."""
    existing = db.scalar(
        select(ProviderSettlement.id).where(
            ProviderSettlement.provider == payload.provider,
            ProviderSettlement.settlement_reference == payload.settlement_reference,
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Settlement reference already exists for this provider.",
        )

    settlement = ProviderSettlement(
        provider=payload.provider,
        settlement_reference=payload.settlement_reference,
        gross_amount_paise=payload.gross_amount_paise,
        fees_paise=payload.fees_paise,
        net_amount_paise=payload.net_amount_paise,
        settlement_date=payload.settlement_date,
        status=payload.status,
    )
    db.add(settlement)
    db.flush()

    record_audit_event(
        db,
        actor_user_id=admin_user.id,
        entity_type="provider_settlement",
        entity_id=settlement.id,
        action="PROVIDER_SETTLEMENT_RECORDED",
        new_values={
            "provider": settlement.provider.value,
            "settlement_reference": settlement.settlement_reference,
            "net_amount_paise": settlement.net_amount_paise,
        },
        context=context,
    )
    db.commit()
    db.refresh(settlement)
    return settlement


def create_reconciliation_record(
    db: Session,
    *,
    payload: ReconciliationCreateRequest,
    admin_user: User,
    context: RequestContext,
) -> ReconciliationRecord:
    """Reconcile a payment attempt against a provider settlement batch."""
    settlement = db.get(ProviderSettlement, payload.provider_settlement_id)
    if settlement is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider settlement not found.",
        )
    attempt = db.get(PaymentAttempt, payload.payment_attempt_id)
    if attempt is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment attempt not found.",
        )

    existing = db.scalar(
        select(ReconciliationRecord.id).where(
            ReconciliationRecord.provider_settlement_id == settlement.id,
            ReconciliationRecord.payment_attempt_id == attempt.id,
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Reconciliation record already exists for this settlement and payment.",
        )

    difference = payload.actual_amount_paise - payload.expected_amount_paise
    rec_status = (
        ReconciliationStatus.MATCHED if difference == 0 else ReconciliationStatus.MISMATCHED
    )
    record = ReconciliationRecord(
        provider_settlement_id=settlement.id,
        payment_attempt_id=attempt.id,
        expected_amount_paise=payload.expected_amount_paise,
        actual_amount_paise=payload.actual_amount_paise,
        difference_paise=difference,
        status=rec_status,
    )
    db.add(record)
    db.flush()

    record_audit_event(
        db,
        actor_user_id=admin_user.id,
        entity_type="reconciliation_record",
        entity_id=record.id,
        action="PAYMENT_RECONCILED",
        new_values={
            "difference_paise": difference,
            "status": rec_status.value,
        },
        context=context,
    )
    db.commit()
    db.refresh(record)
    return record


def create_recurring_mandate(
    db: Session,
    *,
    donor: User,
    payload: RecurringMandateCreateRequest,
    settings: Settings,
    context: RequestContext,
) -> RecurringMandate:
    """Create a recurring donation mandate for a KYC-approved donor."""
    if payload.provider == PaymentProvider.MOCK and (
        not settings.MOCK_MODE or settings.ENVIRONMENT == "production"
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="MOCK payment provider is disabled unless MOCK_MODE=true in non-production.",
        )

    mandate = RecurringMandate(
        user_id=donor.id,
        provider=payload.provider,
        provider_mandate_id=f"mnd_{payload.provider.value.lower()}_{uuid.uuid4().hex[:14]}",
        amount_paise=payload.amount_paise,
        frequency=payload.frequency,
        status=MandateStatus.CREATED,
        next_charge_at=payload.next_charge_at,
    )
    db.add(mandate)
    db.flush()

    record_audit_event(
        db,
        actor_user_id=donor.id,
        entity_type="recurring_mandate",
        entity_id=mandate.id,
        action="RECURRING_MANDATE_CREATED",
        new_values={
            "provider": mandate.provider.value,
            "amount_paise": mandate.amount_paise,
            "frequency": mandate.frequency.value,
        },
        context=context,
    )
    db.commit()
    db.refresh(mandate)
    return mandate


def update_recurring_mandate_status(
    db: Session,
    *,
    mandate_id: uuid.UUID,
    new_status: MandateStatus,
    actor: User,
    is_admin: bool,
    context: RequestContext,
) -> RecurringMandate:
    """Transition recurring mandate status (owner or admin)."""
    mandate = db.get(RecurringMandate, mandate_id)
    if mandate is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recurring mandate not found.",
        )
    if mandate.user_id != actor.id and not is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to modify this mandate.",
        )
    if mandate.status == MandateStatus.CANCELLED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cancelled mandates cannot be reactivated.",
        )

    old_status = mandate.status
    mandate.status = new_status
    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="recurring_mandate",
        entity_id=mandate.id,
        action="RECURRING_MANDATE_STATUS_UPDATED",
        old_values={"status": old_status.value},
        new_values={"status": new_status.value},
        context=context,
    )
    db.commit()
    db.refresh(mandate)
    return mandate
