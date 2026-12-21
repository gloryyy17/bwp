# Database and Migration Guide

## Database Architecture

SQLAlchemy ORM models cover users, roles, refresh tokens, KYC submissions/documents, causes, donations, payments, ledger entries, referrals and audit events.

Alembic controls schema changes. The repository migration chain uses one merge head:

```text
900c98342389
  -> 4e2d9a1c7f31
    -> 71bc6f4a8d20
      -> 8d30c41a5f2b
  -> b6c4a9d21f70 (merge of 4e2d9a1c7f31 and 8d30c41a5f2b)
```

The repository migration head is `b6c4a9d21f70`. Verify it with:

```powershell
.\\.venv\\Scripts\\python.exe -m alembic heads
```

## Verified Supabase Schema Status

- Target project `scwaolrnqowcuzjnebdt` (`aws-1-eu-west-1.pooler.supabase.com:5432`, `sslmode=require`) is migrated to `b6c4a9d21f70` with all `25` BWP tables, `18` enums, `3` immutability/self-referral functions, `4` trigger definitions, `119` indexes, and `107` table constraints verified via `alembic check` (`No new upgrade operations detected.`).

## Migration Safety

Before any production data transfer or schema change:

1. Take and verify a recoverable `pg_dump` / Supabase backup.
2. Verify Supabase backup/PITR availability.
3. Restore to an isolated staging database when testing destructive changes.
4. Run migrations and verify `alembic check`.
5. Test row integrity before executing any data migration.
6. Obtain explicit production authorization before running data transfers (`scripts/migrate_to_supabase.py`).
