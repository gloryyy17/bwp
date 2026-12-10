"""Referral codes and referral redemption models with anti-self-referral guard."""

import uuid
from datetime import datetime

from sqlalchemy import (
    DDL,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    Uuid,
    event,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class ReferralCode(Base):
    """Unique referral code issued to an eligible platform user."""

    __tablename__ = "referral_codes"
    __table_args__ = (
        Index("ix_referral_codes_user_id", "user_id"),
        Index("ix_referral_codes_is_active", "is_active"),
        Index("ix_referral_codes_created_at", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    code: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )


class ReferralRedemption(Base):
    """Tracks a single referral code redemption per referred user."""

    __tablename__ = "referral_redemptions"
    __table_args__ = (
        UniqueConstraint("referred_user_id", name="uq_referral_redemptions_referred_user_id"),
        Index("ix_referral_redemptions_referral_code_id", "referral_code_id"),
        Index("ix_referral_redemptions_redeemed_at", "redeemed_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    referral_code_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("referral_codes.id", ondelete="RESTRICT"),
        nullable=False,
    )
    referred_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    redeemed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )


_PREVENT_SELF_REFERRAL_FUNCTION_DDL = DDL(
    """
    CREATE OR REPLACE FUNCTION prevent_self_referral()
    RETURNS TRIGGER AS $$
    DECLARE
        code_owner_id UUID;
    BEGIN
        SELECT user_id INTO code_owner_id
        FROM referral_codes
        WHERE id = NEW.referral_code_id;

        IF code_owner_id IS NOT NULL AND code_owner_id = NEW.referred_user_id THEN
            RAISE EXCEPTION 'Self-referral is not allowed';
        END IF;
        RETURN NEW;
    END;
    $$ LANGUAGE plpgsql;
    """
)

_PREVENT_SELF_REFERRAL_TRIGGER_DDL = DDL(
    """
    DROP TRIGGER IF EXISTS trg_prevent_self_referral ON referral_redemptions;
    CREATE TRIGGER trg_prevent_self_referral
    BEFORE INSERT OR UPDATE ON referral_redemptions
    FOR EACH ROW
    EXECUTE FUNCTION prevent_self_referral();
    """
)

event.listen(
    ReferralRedemption.__table__,
    "after_create",
    _PREVENT_SELF_REFERRAL_FUNCTION_DDL.execute_if(dialect="postgresql"),
)
event.listen(
    ReferralRedemption.__table__,
    "after_create",
    _PREVENT_SELF_REFERRAL_TRIGGER_DDL.execute_if(dialect="postgresql"),
)
