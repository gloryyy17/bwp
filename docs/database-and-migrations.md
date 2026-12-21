# Database and Migration Guide

## Database Architecture

SQLAlchemy ORM models cover users, roles, refresh tokens, KYC submissions/documents, causes, donations, payments, ledger entries, referrals and audit events.

Alembic controls schema changes. The repository migration chain uses one merge head:

```text
900c98342389
  -> 71bc6f4a8d20
  -> b6c4a9d21f70

900c98342389
  -> 4e2d9a1c7f31
  -> b6c4a9d21f70
```

The repository migration head is `b6c4a9d21f70`. Verify it with:

```powershell
.\\.venv\\Scripts\\python.exe -m alembic heads
```

## Migration Safety

Before any production migration:

1. Take and verify a source backup.
2. Verify Supabase backup/PITR availability.
3. Restore to an isolated staging database.
4. Run migrations in staging.
5. Test the migration script and row integrity.
6. Obtain separate production authorization.

Do not run `alembic upgrade head`, copy data or execute `scripts/migrate_to_supabase.py` against production from this documentation phase.
