"""Seed development database with an Admin, Admin Referral Code, and BWP Welfare Causes."""

from sqlalchemy import select

import app.models  # noqa: F401
from app.core.database import Base, SessionLocal, engine
from app.core.security import hash_password, utc_now
from app.models.access import Role, UserRole
from app.models.cause import Cause, CauseStatus, UtilizationReport, UtilizationReportStatus
from app.models.referral import ReferralCode
from app.models.user import AccountStatus, KYCStatus, User


def seed() -> None:
    """Create tables (if SQLite/dev) and idempotently seed Admin, referral code, and causes."""
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        for role_name in ("DONOR", "ORGANIZATION", "KYC_REVIEWER", "ADMIN", "SUPER_ADMIN"):
            if db.scalar(select(Role).where(Role.name == role_name)) is None:
                db.add(Role(name=role_name, description=f"{role_name} platform role"))
        db.flush()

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
            for r_name in ("ADMIN", "ORGANIZATION", "DONOR"):
                role = db.scalar(select(Role).where(Role.name == r_name))
                if role is not None:
                    db.add(UserRole(user_id=admin.id, role_id=role.id))

        if db.scalar(select(ReferralCode).where(ReferralCode.code == "BWP-ADMIN2026")) is None:
            db.add(
                ReferralCode(
                    user_id=admin.id,
                    code="BWP-ADMIN2026",
                    is_active=True,
                )
            )

        existing_titles = set(db.scalars(select(Cause.title)).all())
        sample_causes = [
            (
                "Monastic Healthcare & Medicine Support",
                (
                    "Primary medical clinics, cataract surgeries, and essential medicines "
                    "for elderly monks and rural elders."
                ),
                "HEALTHCARE",
                10000,
                "Mobile Clinic & Essential Medicines Q4",
                18500000,
                "evidence-vault/2026-q4-med-invoices.pdf",
            ),
            (
                "Community Education & Nalanda Scholarship",
                (
                    "Textbooks, digital study kits, and residential school scholarships "
                    "for first-generation rural students."
                ),
                "EDUCATION",
                5000,
                "Winter Term Tuition & Book Kits",
                24100000,
                "evidence-vault/2026-nalanda-kits.pdf",
            ),
            (
                "Daily Annadaan & Vihara Nutrition Kitchen",
                (
                    "Nutritious warm meals served daily to senior citizens, travelling "
                    "pilgrims, and community learners."
                ),
                "FOOD_SEVA",
                3000,
                "Monthly Annadaan Grain & Kitchen Supply",
                12200000,
                "evidence-vault/2026-annadaan-ledger.pdf",
            ),
            (
                "Elder Vihara Shelter & Winter Care",
                (
                    "Solar water heating, bedding, and assisted living support for "
                    "abandoned senior residents."
                ),
                "ELDER_CARE",
                10000,
                None,
                0,
                None,
            ),
        ]

        for title, desc, cat, min_paise, rep_title, rep_spent, rep_ref in sample_causes:
            if title in existing_titles:
                continue
            cause = Cause(
                organization_user_id=admin.id,
                title=title,
                description=desc,
                category=cat,
                status=CauseStatus.ACTIVE,
                min_allocation_paise=min_paise,
            )
            db.add(cause)
            db.flush()
            if rep_title and rep_ref:
                db.add(
                    UtilizationReport(
                        cause_id=cause.id,
                        report_title=rep_title,
                        description=f"Verified expenditure for {title}.",
                        amount_spent_paise=rep_spent,
                        evidence_reference=rep_ref,
                        verified_at=utc_now(),
                        status=UtilizationReportStatus.VERIFIED,
                    )
                )

        db.commit()
        print("Seeded Admin (admin@bwp.org / BwpAdmin#2026!), code BWP-ADMIN2026, and BWP causes.")


if __name__ == "__main__":
    seed()
