"""Shared FastAPI dependencies for authentication and server-side RBAC."""

import uuid
from collections.abc import Callable

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.models.access import Role, UserRole
from app.models.user import AccountStatus, User

_bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    x_dev_user_id: str | None = Header(default=None, alias="X-Dev-User-Id"),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> User:
    """Resolve and validate the authenticated active user from a Bearer JWT."""
    # TODO-remove: dev-only auth stub for M3/M4 testing before Person A's auth merges
    if (
        credentials is None
        and settings.DEV_AUTH_STUB_ENABLED
        and settings.ENVIRONMENT != "production"
        and x_dev_user_id
    ):
        try:
            stub_user_id = uuid.UUID(x_dev_user_id)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid X-Dev-User-Id header.",
            ) from exc
        stub_user = db.get(User, stub_user_id)
        if stub_user is None or stub_user.account_status != AccountStatus.ACTIVE:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Dev stub user is inactive or unavailable.",
            )
        return stub_user

    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided.",
        )

    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.SECRET_KEY.get_secret_value(),
            algorithms=[settings.JWT_ALGORITHM],
        )
        subject = payload.get("sub")
        if not subject:
            raise ValueError("Missing subject claim")
        user_id = uuid.UUID(str(subject))
    except (JWTError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
        ) from exc

    user = db.get(User, user_id)
    if user is None or user.account_status != AccountStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive or unavailable.",
        )
    return user


def get_user_roles(db: Session, user_id: uuid.UUID) -> set[str]:
    """Return the normalized uppercase role names assigned to a user."""
    stmt = (
        select(Role.name)
        .join(UserRole, UserRole.role_id == Role.id)
        .where(UserRole.user_id == user_id)
    )
    return {name.upper() for name in db.scalars(stmt).all()}


def require_roles(*allowed_roles: str) -> Callable[..., User]:
    """Dependency factory enforcing server-side role membership."""
    normalized_allowed = {role.upper() for role in allowed_roles}

    def _checker(
        current_user: User = Depends(get_current_user),
        x_dev_roles: str | None = Header(default=None, alias="X-Dev-Roles"),
        db: Session = Depends(get_db),
        settings: Settings = Depends(get_settings),
    ) -> User:
        user_roles = get_user_roles(db, current_user.id)
        # TODO-remove: dev-only role stub header before Person A's auth merges
        if (
            not user_roles
            and settings.DEV_AUTH_STUB_ENABLED
            and settings.ENVIRONMENT != "production"
            and x_dev_roles
        ):
            user_roles = {r.strip().upper() for r in x_dev_roles.split(",") if r.strip()}
        if not (user_roles & normalized_allowed):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions for this operation.",
            )
        return current_user

    return _checker


def require_admin_reauth(
    x_admin_reauth_token: str | None = Header(default=None, alias="X-Admin-Reauth-Token"),
    admin_user: User = Depends(require_roles("SUPER_ADMIN", "ADMIN")),
    settings: Settings = Depends(get_settings),
) -> User:
    """Enforce fresh admin re-authentication via X-Admin-Reauth-Token for sensitive actions."""
    if not x_admin_reauth_token:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin re-authentication required for sensitive action.",
        )

    try:
        payload = jwt.decode(
            x_admin_reauth_token,
            settings.SECRET_KEY.get_secret_value(),
            algorithms=[settings.JWT_ALGORITHM],
        )
        if payload.get("scope") != "admin_reauth":
            raise ValueError("Invalid re-auth scope")
        if str(payload.get("sub")) != str(admin_user.id):
            raise ValueError("Re-auth token subject mismatch")
    except (JWTError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid or expired admin re-authentication token.",
        ) from exc

    return admin_user
