"""Local-only helper for creating the first SUPER_ADMIN account."""

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.access import Role, UserRole
from app.models.user import AccountStatus, KYCStatus, User
from app.schemas.auth import RegisterRequest

_SUPER_ADMIN_BOOTSTRAP_LOCK_ID = 4_343_672


def create_initial_super_admin(
    db: Session,
    *,
    full_name: str,
    email: str,
    password: str,
) -> User:
    """Create the initial super-admin account when no one currently holds that role."""
    if db.get_bind().dialect.name == "postgresql":
        db.execute(
            text("SELECT pg_advisory_xact_lock(:lock_id)"),
            {"lock_id": _SUPER_ADMIN_BOOTSTRAP_LOCK_ID},
        )

    user_data = RegisterRequest(full_name=full_name, email=email, password=password)
    super_admin_assignment = db.scalar(
        select(UserRole.id)
        .join(Role, Role.id == UserRole.role_id)
        .where(Role.name == "SUPER_ADMIN")
        .limit(1)
    )
    if super_admin_assignment is not None:
        raise RuntimeError("A SUPER_ADMIN account already exists; use the existing admin workflow.")
    if db.scalar(select(User.id).where(User.email == user_data.email)) is not None:
        raise RuntimeError("That email already belongs to an account; choose a different email.")

    role = db.scalar(select(Role).where(Role.name == "SUPER_ADMIN"))
    if role is None:
        role = Role(name="SUPER_ADMIN", description="Platform super administrator")
        db.add(role)
        db.flush()

    user = User(
        full_name=user_data.full_name,
        email=user_data.email,
        password_hash=hash_password(user_data.password),
        kyc_status=KYCStatus.PENDING,
        account_status=AccountStatus.ACTIVE,
    )
    db.add(user)
    db.flush()
    db.add(UserRole(user_id=user.id, role_id=role.id))
    db.commit()
    db.refresh(user)
    return user
