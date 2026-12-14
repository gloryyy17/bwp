"""Seed development database with Admin, Referral Code, and localized BWP Welfare Causes."""

from sqlalchemy import select

import app.models  # noqa: F401
from app.core.database import Base, SessionLocal, engine
from app.core.security import hash_password
from app.models.access import Role, UserRole
from app.models.referral import ReferralCode
from app.models.user import AccountStatus, KYCStatus, User
from app.services.seed_causes import ensure_dev_sqlite_schema, seed_sample_causes


def seed() -> None:
    """Upgrade SQLite dev schema if needed and seed Admin, referral code, and causes."""
    Base.metadata.create_all(bind=engine)
    ensure_dev_sqlite_schema(engine)

    with SessionLocal() as db:
        role_names = (
            "DONOR",
            "ORGANIZATION",
            "KYC_REVIEWER",
            "CONTENT_ADMIN",
            "FINANCE_ADMIN",
            "ADMIN",
            "SUPER_ADMIN",
        )
        roles_by_name: dict[str, Role] = {}
        for role_name in role_names:
            role = db.scalar(select(Role).where(Role.name == role_name))
            if role is None:
                role = Role(name=role_name, description=f"{role_name} platform role")
                db.add(role)
                db.flush()
            roles_by_name[role_name] = role

        admin = db.scalar(select(User).where(User.email == "admin@bwp.org"))
        if admin is None:
            admin = User(
                full_name="BWP Sangha Admin",
                email="admin@bwp.org",
                phone="+919800000001",
                password_hash=hash_password("BwpAdmin#2026!"),
                kyc_status=KYCStatus.APPROVED,
                account_status=AccountStatus.ACTIVE,
            )
            db.add(admin)
            db.flush()

        existing_role_ids = set(
            db.scalars(select(UserRole.role_id).where(UserRole.user_id == admin.id)).all()
        )
        for r_name in role_names:
            role = roles_by_name[r_name]
            if role.id not in existing_role_ids:
                db.add(UserRole(user_id=admin.id, role_id=role.id))

        if db.scalar(select(ReferralCode).where(ReferralCode.code == "BWP-ADMIN2026")) is None:
            db.add(
                ReferralCode(
                    user_id=admin.id,
                    code="BWP-ADMIN2026",
                    is_active=True,
                )
            )

        seed_sample_causes(db=db, owner_user=admin)
        db.commit()
        print(
            "Seeded Admin (admin@bwp.org / BwpAdmin#2026!), code BWP-ADMIN2026, and BWP causes."
        )


if __name__ == "__main__":
    seed()
