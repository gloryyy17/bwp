"""Administrative audit log inspection endpoints."""

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models.audit import AuditEvent
from app.models.user import User
from app.schemas.common import AuditEventRead

router = APIRouter(prefix="/admin", tags=["Admin & Audit"])


@router.get(
    "/audit-events",
    response_model=list[AuditEventRead],
    summary="Query immutable security and financial audit events (Admin only)",
)
def list_audit_events(
    entity_type: str | None = Query(default=None),
    action: str | None = Query(default=None),
    actor_user_id: uuid.UUID | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
) -> list[AuditEventRead]:
    """Return audit events filtered by entity type, action, or actor."""
    stmt = select(AuditEvent)
    if entity_type is not None:
        stmt = stmt.where(AuditEvent.entity_type == entity_type.strip())
    if action is not None:
        stmt = stmt.where(AuditEvent.action == action.strip())
    if actor_user_id is not None:
        stmt = stmt.where(AuditEvent.actor_user_id == actor_user_id)
    stmt = stmt.order_by(AuditEvent.created_at.desc()).offset(offset).limit(limit)
    events = list(db.scalars(stmt).all())
    return [AuditEventRead.model_validate(item) for item in events]
