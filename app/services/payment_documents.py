"""Authorization and verified payment data for downloadable donation documents."""

import uuid
from dataclasses import dataclass
from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_user_roles
from app.models.cause import Cause
from app.models.donation import DonationAllocation, DonationIntent, DonationIntentStatus
from app.models.payment import (
    PaymentAttempt,
    PaymentAttemptStatus,
    Refund,
    RefundStatus,
    VerifiedPayment,
)
from app.models.user import User


@dataclass(frozen=True)
class VerifiedDonationDocument:
    """Verified donation fields shared by certificate and receipt generation."""

    payment_attempt_id: uuid.UUID
    verified_payment_id: uuid.UUID
    donor_name: str
    amount_paise: int
    currency: str
    verified_at: datetime
    verification_reference: str
    payment_method: str
    cause_allocations: list[tuple[str, int]]


def get_verified_donation_document(
    db: Session,
    *,
    payment_attempt_id: uuid.UUID,
    viewer: User,
) -> VerifiedDonationDocument:
    """Load a verified, non-refunded donation after enforcing donor/admin access."""
    attempt = db.get(PaymentAttempt, payment_attempt_id)
    if attempt is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment attempt not found.",
        )
    intent = db.get(DonationIntent, attempt.donation_intent_id)
    if intent is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Donation intent not found.",
        )

    roles = set(get_user_roles(db, viewer.id))
    if intent.user_id != viewer.id and not roles.intersection({"ADMIN", "SUPER_ADMIN"}):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment attempt not found.",
        )

    verified = db.scalar(
        select(VerifiedPayment).where(VerifiedPayment.payment_attempt_id == attempt.id)
    )
    if (
        attempt.status != PaymentAttemptStatus.SUCCEEDED
        or intent.status != DonationIntentStatus.PAID
        or verified is None
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Donation documents are available only after payment verification.",
        )
    successful_refund = db.scalar(
        select(Refund.id).where(
            Refund.payment_attempt_id == attempt.id,
            Refund.status == RefundStatus.SUCCEEDED,
        )
    )
    if successful_refund is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Donation documents are unavailable for a refunded donation.",
        )

    donor = db.get(User, intent.user_id)
    if donor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Donor account not found.",
        )
    allocations = db.execute(
        select(Cause.title, DonationAllocation.amount_paise)
        .join(Cause, Cause.id == DonationAllocation.cause_id)
        .where(DonationAllocation.donation_intent_id == intent.id)
        .order_by(Cause.title)
    ).all()
    return VerifiedDonationDocument(
        payment_attempt_id=attempt.id,
        verified_payment_id=verified.id,
        donor_name=donor.full_name,
        amount_paise=verified.verified_amount_paise,
        currency=intent.currency,
        verified_at=verified.verified_at,
        verification_reference=verified.verification_reference,
        payment_method=attempt.provider.value,
        cause_allocations=[(title, amount) for title, amount in allocations],
    )
