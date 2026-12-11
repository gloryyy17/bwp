"""Append-only financial ledger service (insert and read only; never update or delete)."""

import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.donation import DonationIntent
from app.models.ledger import LedgerEntry, LedgerEntryType
from app.models.payment import PaymentAttempt
from app.models.user import User
from app.services.audit import RequestContext, record_audit_event


def post_credit_entry(
    db: Session,
    *,
    donation_intent_id: uuid.UUID,
    payment_attempt_id: uuid.UUID,
    amount_paise: int,
    reference: str,
) -> LedgerEntry:
    """Append a CREDIT ledger entry for a verified payment."""
    entry = LedgerEntry(
        donation_intent_id=donation_intent_id,
        payment_attempt_id=payment_attempt_id,
        entry_type=LedgerEntryType.CREDIT,
        amount_paise=amount_paise,
        reference=reference,
    )
    db.add(entry)
    db.flush()
    return entry


def post_reversal_entry(
    db: Session,
    *,
    original_entry: LedgerEntry,
    payment_attempt_id: uuid.UUID | None,
    amount_paise: int,
    reference: str,
    reason: str,
) -> LedgerEntry:
    """Append a REVERSAL ledger entry referencing an existing original entry."""
    entry = LedgerEntry(
        donation_intent_id=original_entry.donation_intent_id,
        payment_attempt_id=payment_attempt_id,
        original_entry_id=original_entry.id,
        entry_type=LedgerEntryType.REVERSAL,
        amount_paise=amount_paise,
        reference=reference,
        adjustment_reason=reason,
    )
    db.add(entry)
    db.flush()
    return entry


def post_adjustment_entry(
    db: Session,
    *,
    donation_intent_id: uuid.UUID,
    payment_attempt_id: uuid.UUID | None,
    amount_paise: int,
    reference: str,
    reason: str,
    admin_user: User,
    context: RequestContext,
) -> LedgerEntry:
    """Append a manual ADJUSTMENT ledger entry with mandatory reason and audit trail."""
    intent = db.get(DonationIntent, donation_intent_id)
    if intent is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Donation intent not found.",
        )
    if payment_attempt_id is not None:
        attempt = db.get(PaymentAttempt, payment_attempt_id)
        if attempt is None or attempt.donation_intent_id != intent.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Payment attempt does not belong to the specified donation intent.",
            )

    existing_ref = db.scalar(select(LedgerEntry.id).where(LedgerEntry.reference == reference))
    if existing_ref is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ledger reference already exists.",
        )

    entry = LedgerEntry(
        donation_intent_id=donation_intent_id,
        payment_attempt_id=payment_attempt_id,
        entry_type=LedgerEntryType.ADJUSTMENT,
        amount_paise=amount_paise,
        reference=reference,
        adjustment_reason=reason,
    )
    db.add(entry)
    db.flush()

    record_audit_event(
        db,
        actor_user_id=admin_user.id,
        entity_type="ledger_entry",
        entity_id=entry.id,
        action="LEDGER_ADJUSTMENT_POSTED",
        new_values={
            "donation_intent_id": str(donation_intent_id),
            "amount_paise": amount_paise,
            "reference": reference,
            "adjustment_reason": reason,
        },
        context=context,
    )
    db.commit()
    db.refresh(entry)
    return entry


def list_ledger_entries(
    db: Session,
    *,
    donation_intent_id: uuid.UUID | None,
    entry_type: LedgerEntryType | None,
    limit: int,
    offset: int,
) -> list[LedgerEntry]:
    """Read-only query over append-only ledger entries."""
    stmt = select(LedgerEntry)
    if donation_intent_id is not None:
        stmt = stmt.where(LedgerEntry.donation_intent_id == donation_intent_id)
    if entry_type is not None:
        stmt = stmt.where(LedgerEntry.entry_type == entry_type)
    stmt = stmt.order_by(LedgerEntry.created_at.desc()).offset(offset).limit(limit)
    return list(db.scalars(stmt).all())
