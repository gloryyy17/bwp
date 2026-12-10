"""Append-only financial ledger model and immutability enforcement.

Append-only enforcement layers:
1. PostgreSQL trigger (`trg_ledger_entries_immutable`): Fires `BEFORE UPDATE OR DELETE`
   on `ledger_entries` and raises an exception, blocking any SQL-level mutation even if
   application code or manual queries attempt an update or delete.
2. SQLAlchemy ORM guards (`before_update` and `before_delete` listeners): Reject accidental
   ORM-level modifications before SQL is even emitted.
3. Database CHECK constraints:
   - `amount_paise > 0` guarantees positive monetary amounts.
   - `REVERSAL` entries must reference an existing `original_entry_id` (and not themselves).
   - `ADJUSTMENT` entries must include a non-empty `adjustment_reason`.
4. Foreign keys use `ON DELETE RESTRICT` so upstream records cannot cascade-delete ledger rows.
"""

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    DDL,
    BigInteger,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    String,
    Text,
    Uuid,
    event,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class LedgerEntryType(StrEnum):
    """Valid accounting entry classifications in the append-only ledger."""

    CREDIT = "CREDIT"
    REVERSAL = "REVERSAL"
    ADJUSTMENT = "ADJUSTMENT"


class LedgerEntry(Base):
    """Immutable append-only financial ledger entry in integer paise."""

    __tablename__ = "ledger_entries"
    __table_args__ = (
        CheckConstraint("amount_paise > 0", name="positive_amount"),
        CheckConstraint(
            "entry_type != 'REVERSAL' OR original_entry_id IS NOT NULL",
            name="reversal_requires_original_entry",
        ),
        CheckConstraint(
            "original_entry_id IS NULL OR original_entry_id != id",
            name="no_self_reversal",
        ),
        CheckConstraint(
            "entry_type != 'ADJUSTMENT' OR "
            "(adjustment_reason IS NOT NULL AND char_length(btrim(adjustment_reason)) > 0)",
            name="adjustment_requires_reason",
        ),
        Index("ix_ledger_entries_donation_intent_id", "donation_intent_id"),
        Index("ix_ledger_entries_payment_attempt_id", "payment_attempt_id"),
        Index("ix_ledger_entries_original_entry_id", "original_entry_id"),
        Index("ix_ledger_entries_entry_type", "entry_type"),
        Index("ix_ledger_entries_created_at", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    donation_intent_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("donation_intents.id", ondelete="RESTRICT"),
        nullable=False,
    )
    payment_attempt_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("payment_attempts.id", ondelete="RESTRICT"),
        nullable=True,
    )
    original_entry_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("ledger_entries.id", ondelete="RESTRICT"),
        nullable=True,
    )
    entry_type: Mapped[LedgerEntryType] = mapped_column(
        Enum(
            LedgerEntryType,
            name="ledger_entry_type_enum",
            native_enum=True,
        ),
        nullable=False,
    )
    amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    reference: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    adjustment_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )


@event.listens_for(LedgerEntry, "before_update")
def _prevent_ledger_entry_update(*_args: object) -> None:
    raise ValueError("LedgerEntry is append-only; updates are prohibited")


@event.listens_for(LedgerEntry, "before_delete")
def _prevent_ledger_entry_delete(*_args: object) -> None:
    raise ValueError("LedgerEntry is append-only; deletes are prohibited")


_PREVENT_LEDGER_MUTATION_FUNCTION_DDL = DDL(
    """
    CREATE OR REPLACE FUNCTION prevent_ledger_mutation()
    RETURNS TRIGGER AS $$
    BEGIN
        RAISE EXCEPTION 'ledger_entries is append-only; % operations are prohibited', TG_OP;
    END;
    $$ LANGUAGE plpgsql;
    """
)

_PREVENT_LEDGER_MUTATION_TRIGGER_DDL = DDL(
    """
    DROP TRIGGER IF EXISTS trg_ledger_entries_immutable ON ledger_entries;
    CREATE TRIGGER trg_ledger_entries_immutable
    BEFORE UPDATE OR DELETE ON ledger_entries
    FOR EACH ROW
    EXECUTE FUNCTION prevent_ledger_mutation();
    """
)

event.listen(
    LedgerEntry.__table__,
    "after_create",
    _PREVENT_LEDGER_MUTATION_FUNCTION_DDL.execute_if(dialect="postgresql"),
)
event.listen(
    LedgerEntry.__table__,
    "after_create",
    _PREVENT_LEDGER_MUTATION_TRIGGER_DDL.execute_if(dialect="postgresql"),
)
