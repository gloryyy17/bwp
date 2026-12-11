"""Idempotent donation intent creation and cause allocation validation."""

import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.cause import Cause, CauseStatus
from app.models.donation import DonationAllocation, DonationIntent, DonationIntentStatus
from app.models.user import User
from app.schemas.donation import DonationIntentCreateRequest
from app.services.audit import RequestContext, record_audit_event


def _load_intent_allocations(
    db: Session,
    intent_id: uuid.UUID,
) -> list[DonationAllocation]:
    return list(
        db.scalars(
            select(DonationAllocation)
            .where(DonationAllocation.donation_intent_id == intent_id)
            .order_by(DonationAllocation.cause_id.asc())
        ).all()
    )


def create_donation_intent(
    db: Session,
    *,
    donor: User,
    payload: DonationIntentCreateRequest,
    context: RequestContext,
) -> tuple[DonationIntent, list[DonationAllocation]]:
    """Create or idempotently replay a cause-allocated donation intent."""
    existing = db.scalar(
        select(DonationIntent).where(DonationIntent.idempotency_key == payload.idempotency_key)
    )
    if existing is not None:
        if existing.user_id != donor.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Idempotency key belongs to another user.",
            )
        existing_allocations = _load_intent_allocations(db, existing.id)
        existing_pairs = sorted((a.cause_id, a.amount_paise) for a in existing_allocations)
        requested_pairs = sorted((a.cause_id, a.amount_paise) for a in payload.allocations)
        if existing.currency != payload.currency or existing_pairs != requested_pairs:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Idempotency key already used with different donation parameters.",
            )
        return existing, existing_allocations

    cause_ids = [item.cause_id for item in payload.allocations]
    causes = {
        cause.id: cause for cause in db.scalars(select(Cause).where(Cause.id.in_(cause_ids))).all()
    }
    if len(causes) != len(cause_ids):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="One or more allocated causes do not exist.",
        )

    for alloc in payload.allocations:
        cause = causes[alloc.cause_id]
        if cause.status != CauseStatus.ACTIVE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cause '{cause.title}' is not ACTIVE.",
            )
        if alloc.amount_paise < cause.min_allocation_paise:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Allocation for cause '{cause.title}' must be at least "
                    f"{cause.min_allocation_paise} paise."
                ),
            )

    total_amount_paise = sum(item.amount_paise for item in payload.allocations)
    intent = DonationIntent(
        user_id=donor.id,
        idempotency_key=payload.idempotency_key,
        amount_paise=total_amount_paise,
        currency=payload.currency,
        status=DonationIntentStatus.CREATED,
    )
    db.add(intent)
    db.flush()

    allocations: list[DonationAllocation] = []
    for item in payload.allocations:
        allocation = DonationAllocation(
            donation_intent_id=intent.id,
            cause_id=item.cause_id,
            amount_paise=item.amount_paise,
        )
        db.add(allocation)
        allocations.append(allocation)
    db.flush()

    record_audit_event(
        db,
        actor_user_id=donor.id,
        entity_type="donation_intent",
        entity_id=intent.id,
        action="DONATION_INTENT_CREATED",
        new_values={
            "amount_paise": intent.amount_paise,
            "currency": intent.currency,
            "cause_count": len(allocations),
        },
        context=context,
    )
    db.commit()
    db.refresh(intent)
    for allocation in allocations:
        db.refresh(allocation)
    return intent, allocations


def list_donation_intents(
    db: Session,
    *,
    actor: User,
    is_admin: bool,
    limit: int,
    offset: int,
) -> list[tuple[DonationIntent, list[DonationAllocation]]]:
    """List donation intents for the donor (or all intents for admins)."""
    stmt = select(DonationIntent)
    if not is_admin:
        stmt = stmt.where(DonationIntent.user_id == actor.id)
    stmt = stmt.order_by(DonationIntent.created_at.desc()).offset(offset).limit(limit)
    intents = list(db.scalars(stmt).all())
    return [(intent, _load_intent_allocations(db, intent.id)) for intent in intents]


def get_donation_intent_detail(
    db: Session,
    *,
    intent_id: uuid.UUID,
    actor: User,
    is_admin: bool,
) -> tuple[DonationIntent, list[DonationAllocation]]:
    """Fetch a single donation intent with authorization check."""
    intent = db.get(DonationIntent, intent_id)
    if intent is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Donation intent not found.",
        )
    if intent.user_id != actor.id and not is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to view this donation intent.",
        )
    return intent, _load_intent_allocations(db, intent.id)
