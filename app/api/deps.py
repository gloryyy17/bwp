"""Shared FastAPI dependencies for JWT authentication, RBAC, KYC gates, and audit context."""

import uuid
from collections.abc import Callable

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy import and_, exists, select
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.access import Role, UserRole
from app.models.user import AccountStatus, KYCStatus, User
from app.services.audit import RequestContext, extract_request_context

_bearer_scheme = HTTPBearer(auto_error=False)


def get_request_context(request: Request) -> RequestContext:
    """FastAPI dependency extracting request IP and User-Agent for audit logs."""
    return extract_request_context(request)


def get_user_roles(db: Session, user_id: uuid.UUID) -> list[str]:
    """Return sorted uppercase role names assigned to a user."""
    stmt = (
        select(Role.name)
        .join(UserRole, UserRole.role_id == Role.id)
        .where(UserRole.user_id == user_id)
    )
    return sorted({name.upper() for name in db.scalars(stmt).all()})


_NON_ORG_ROLES = ("DONOR", "ADMIN", "SUPER_ADMIN", "FINANCE_ADMIN")


def is_organization_only_user(db: Session, user_id: uuid.UUID) -> bool:
    """Return True when the user holds ORGANIZATION without donor/admin roles."""
    roles = set(get_user_roles(db, user_id))
    return "ORGANIZATION" in roles and not bool(roles & set(_NON_ORG_ROLES))


def exclude_organization_only_users_clause() -> ColumnElement[bool]:
    """SQL predicate excluding ORGANIZATION-only accounts from donor/KYC queries."""
    has_org_role = exists(
        select(UserRole.id)
        .join(Role, Role.id == UserRole.role_id)
        .where(UserRole.user_id == User.id, Role.name == "ORGANIZATION")
    )
    has_donor_or_admin_role = exists(
        select(UserRole.id)
        .join(Role, Role.id == UserRole.role_id)
        .where(UserRole.user_id == User.id, Role.name.in_(_NON_ORG_ROLES))
    )
    return ~and_(has_org_role, ~has_donor_or_admin_role)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> User:
    """Resolve and validate the active authenticated user from a Bearer JWT."""
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = decode_access_token(credentials.credentials, settings)
        user_id = uuid.UUID(str(payload["sub"]))
    except (JWTError, ValueError, KeyError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    user = db.get(User, user_id)
    if user is None or user.is_archived or user.account_status != AccountStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive or unavailable.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> User | None:
    """Resolve active authenticated user when Bearer credentials are provided."""
    if credentials is None or not credentials.credentials:
        return None
    try:
        payload = decode_access_token(credentials.credentials, settings)
        user_id = uuid.UUID(str(payload["sub"]))
    except (JWTError, ValueError, KeyError):
        return None

    user = db.get(User, user_id)
    if user is None or user.is_archived or user.account_status != AccountStatus.ACTIVE:
        return None
    return user


def require_roles(*allowed_roles: str) -> Callable[..., User]:
    """Dependency factory enforcing server-side role membership."""
    normalized_allowed = {role.upper() for role in allowed_roles}

    def _role_checker(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> User:
        user_roles = set(get_user_roles(db, current_user.id))
        if not (user_roles & normalized_allowed):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions for this operation.",
            )
        return current_user

    return _role_checker


def require_kyc_approved(current_user: User = Depends(get_current_user)) -> User:
    """Ensure the authenticated user has completed and passed KYC approval."""
    if current_user.kyc_status != KYCStatus.APPROVED:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Approved KYC status is required before donating.",
        )
    return current_user
