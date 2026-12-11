"""Donation intent and allocation API endpoints."""

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import (
    get_current_user,
    get_request_context,
    get_user_roles,
    require_kyc_approved,
)
from app.core.database import get_db
from app.models.user import User
from app.schemas.donation import (
    DonationAllocationRead,
    DonationIntentCreateRequest,
    DonationIntentRead,
)
from app.services.audit import RequestContext
from app.services.donation import (
    create_donation_intent,
    get_donation_intent_detail,
    list_donation_intents,
)

router = APIRouter(prefix="/donations", tags=["Donations"])


@router.post(
    "/intents",
    response_model=DonationIntentRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create an idempotent, cause-allocated donation intent (KYC approved required)",
)
def create_intent(
    payload: DonationIntentCreateRequest,
    donor: User = Depends(require_kyc_approved),
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
) -> DonationIntentRead:
    """Create a donation intent and allocate amounts to active causes in integer paise."""
    intent, allocations = create_donation_intent(
        db,
        donor=donor,
        payload=payload,
        context=context,
    )
    return DonationIntentRead(
        id=intent.id,
        user_id=intent.user_id,
        idempotency_key=intent.idempotency_key,
        amount_paise=intent.amount_paise,
        currency=intent.currency,
        status=intent.status,
        created_at=intent.created_at,
        allocations=[DonationAllocationRead.model_validate(a) for a in allocations],
    )


@router.get(
    "/intents",
    response_model=list[DonationIntentRead],
    summary="List donation intents",
)
def list_intents(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[DonationIntentRead]:
    """List donation intents belonging to the caller (or all for admins)."""
    roles = set(get_user_roles(db, current_user.id))
    is_admin = bool(roles & {"ADMIN", "SUPER_ADMIN"})
    rows = list_donation_intents(
        db,
        actor=current_user,
        is_admin=is_admin,
        limit=limit,
        offset=offset,
    )
    return [
        DonationIntentRead(
            id=intent.id,
            user_id=intent.user_id,
            idempotency_key=intent.idempotency_key,
            amount_paise=intent.amount_paise,
            currency=intent.currency,
            status=intent.status,
            created_at=intent.created_at,
            allocations=[DonationAllocationRead.model_validate(a) for a in allocations],
        )
        for intent, allocations in rows
    ]


@router.get(
    "/intents/{intent_id}",
    response_model=DonationIntentRead,
    summary="Get donation intent details",
)
def get_intent(
    intent_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DonationIntentRead:
    """Fetch a single donation intent and its allocations."""
    roles = set(get_user_roles(db, current_user.id))
    is_admin = bool(roles & {"ADMIN", "SUPER_ADMIN"})
    intent, allocations = get_donation_intent_detail(
        db,
        intent_id=intent_id,
        actor=current_user,
        is_admin=is_admin,
    )
    return DonationIntentRead(
        id=intent.id,
        user_id=intent.user_id,
        idempotency_key=intent.idempotency_key,
        amount_paise=intent.amount_paise,
        currency=intent.currency,
        status=intent.status,
        created_at=intent.created_at,
        allocations=[DonationAllocationRead.model_validate(a) for a in allocations],
    )
