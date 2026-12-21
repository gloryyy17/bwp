# BWP Supabase PostgreSQL Integration Report

**Date:** 2026-12-21  
**Workspace:** `C:\Users\pimpa\Downloads\BWP` (branch `pratham`, synced with `origin/pratham` at `4911b83`)  
**Supabase Project Reference:** `scwaolrnqowcuzjnebdt`  
**Target Host & Connection Method:** `aws-1-eu-west-1.pooler.supabase.com:5432` (Supabase IPv4 Session Pooler, `sslmode=require`, SQLAlchemy + `psycopg` v3)

---

## 1. Connection Configuration & Host Verification

- **SQLAlchemy / `psycopg` Setup:**
  - `app/core/database_url.py` (`build_database_url`) normalizes `postgres://` and `postgresql://` URLs to `postgresql+psycopg://` while preserving URL-encoded passwords without double encoding.
  - `app/core/database.py` uses SQLAlchemy 2.0 `DeclarativeBase`, `pool_pre_ping=True`, `pool_size=10`, `max_overflow=20`, `pool_recycle=1800`, `pool_timeout=30`, and `connect_timeout=5`.
- **Environment Separation:**
  - `.env.dev` points `DATABASE_URL` to Supabase (`aws-1-eu-west-1.pooler.supabase.com:5432`, user suffix `scwaolrnqowcuzjnebdt`, `sslmode=require`) and keeps `SOURCE_DATABASE_URL` separate for local PostgreSQL 19.0 (`localhost:5432`).
  - `.env.test.example` and `.env.prod.example` maintain isolated credentials and require non-placeholder `SECRET_KEY`, `PAYMENT_WEBHOOK_SECRET`, and `MOCK_MODE=false` in production (`app/core/config.py`).
- **Connection Verification (`check_db_connections.py`):**
  - `LOCAL SOURCE DATABASE`: `SELECT 1 -> 1`, `Connection: PASS`.
  - `SUPABASE DATABASE`: `SELECT 1 -> 1`, `Connection: PASS`, project reference `scwaolrnqowcuzjnebdt` confirmed via username suffix without exposing credentials or URLs.

---

## 2. Pre-Migration Inspection & Schema Comparison

- **Live Server Version:** `PostgreSQL 17.12 on aarch64-unknown-linux-gnu, compiled by gcc (GCC) 15.2.0, 64-bit` (`current_database() = postgres`).
- **Live Schemas:** `['auth', 'extensions', 'graphql', 'graphql_public', 'public', 'realtime', 'storage', 'vault']`.
- **Pre-Migration `public` Schema State:** `0` tables, `0` enum types, `0` functions, `0` indexes, `0` constraints, and no `alembic_version` table.
- **Required Application Schema (`Base.metadata`):** `25` tables across users, RBAC, referrals, KYC + encrypted document metadata, causes + localization/impact examples/utilization reports, donations/allocations/payments/verified payments/ledger/refunds/settlements/reconciliation/mandates, and audit events.
- **Alembic Migration Chain (`alembic heads` -> `b6c4a9d21f70`):**
  1. `900c98342389` — `initial_m0_schema`
  2. `4e2d9a1c7f31` — `Enforce append-only audit and KYC review event history.`
  3. `71bc6f4a8d20` — `Add metadata for encrypted KYC objects.`
  4. `8d30c41a5f2b` — `Rename unused legacy KYC key metadata while retaining existing records.`
  5. `b6c4a9d21f70` — `Add cause images, goals, translations, and impact examples.` (mergepoint of `4e2d9a1c7f31` and `8d30c41a5f2b`)

All 5 `upgrade()` revisions were audited and verified to be strictly non-destructive (no `DROP`, `TRUNCATE`, `DELETE`, or data overwrites).

---

## 3. Recoverable Pre-Migration Backup

Before executing any DDL on Supabase, `pg_dump.exe` (`PostgreSQL 19.0`) created and verified pre-migration dumps of the `public` schema in the session scratch directory:

- **Custom archive (`-Fc`):** `supabase_pre_migration_public_20261221.dump` (`1,652` bytes) — verified via `pg_restore.exe --list` (`17` lines, zero errors).
- **Plain SQL (`-Fp`):** `supabase_pre_migration_public_20261221.sql` (`875` bytes) — inspected directly (`PostgreSQL database dump complete`).

---

## 4. Applied Alembic Migrations & Post-Migration Schema Verification

Executed `python -m alembic upgrade head` against Supabase `scwaolrnqowcuzjnebdt`:

- Applied sequentially through `b6c4a9d21f70 (head) (mergepoint)`.
- **Alembic Parity (`python -m alembic check`):** `No new upgrade operations detected.`
- **`public.alembic_version`:** `["b6c4a9d21f70"]`.
- **Schema Parity (`verify_supabase_schema.py`):**
  - `bwp_tables_count = 25`, `model_tables_count = 25`
  - `missing_tables = []`, `extra_tables = []`, `column_diffs = {}`
- **All 25 Created BWP Tables:**
  `audit_events`, `cause_status_history`, `cause_translations`, `causes`, `donation_allocations`, `donation_intents`, `impact_examples`, `kyc_documents`, `kyc_review_events`, `kyc_submissions`, `ledger_entries`, `otp_verifications`, `payment_attempts`, `provider_settlements`, `reconciliation_records`, `recurring_mandates`, `referral_codes`, `referral_redemptions`, `refresh_tokens`, `refunds`, `roles`, `user_roles`, `users`, `utilization_reports`, `verified_payments`.
- **PostgreSQL Enums Created (`18`):**
  `account_status_enum`, `cause_status_enum`, `content_locale_enum`, `donation_intent_status_enum`, `impact_example_status_enum`, `kyc_document_type_enum`, `kyc_review_action_enum`, `kyc_status_enum`, `ledger_entry_type_enum`, `mandate_frequency_enum`, `mandate_status_enum`, `otp_purpose_enum`, `payment_attempt_status_enum`, `payment_provider_enum`, `reconciliation_status_enum`, `refund_status_enum`, `settlement_status_enum`, `utilization_report_status_enum`.
- **Database Functions & Triggers Created (`3` functions, `4` trigger definitions):**
  - `prevent_audit_event_mutation()` -> `trg_audit_events_immutable` (`audit_events`), `trg_kyc_review_events_immutable` (`kyc_review_events`)
  - `prevent_ledger_mutation()` -> `trg_ledger_entries_immutable` (`ledger_entries`)
  - `prevent_self_referral()` -> `trg_prevent_self_referral` (`referral_redemptions`)
- **Indexes & Constraints:** `119` indexes and `107` table constraints (`PRIMARY KEY`, `FOREIGN KEY`, `UNIQUE`, `CHECK`) verified in `public`.
- **Existing Data Safety:** All `25` newly created BWP tables start with `0` rows (`non_zero_row_counts = {}`); Supabase-managed schemas (`auth`, `storage`, etc.) were untouched, and no data transfer (`scripts/migrate_to_supabase.py`) was run.

---

## 5. pgAdmin 4 Configuration Status

Inspected `C:\Users\pimpa\AppData\Roaming\pgAdmin\pgadmin4.db` (read-only):

- Server Group `BWP Supabase` contains:
  - Server `#1` (`PostgreSQL 19`): host `aws-1-eu-west-1.pooler.supabase.com`, port `5432`, database `postgres`, username `postgres.scwaolrnqowcuzjnebdt`, `connection_params = {"sslmode": "require", "connect_timeout": 10}`
  - Server `#2` (`BWP Local`): host `localhost`, port `5432`, database `postgres`, username `postgres`, `connection_params = {"sslmode": "prefer", "connect_timeout": 10}`

No existing pgAdmin registrations were overwritten or deleted, and no passwords were stored or exposed in logs.

---

## 6. Live FastAPI Compatibility & Automated Verification

- **Read-Only Live FastAPI Checks (`TestClient(app)` connected to Supabase `scwaolrnqowcuzjnebdt`):**
  - `GET /health` -> `200 OK` (`{"status": "ok", "database": "connected"}`)
  - `GET /api/v1/causes` -> `200 OK` (`[]`)
  - `GET /api/v1/transparency/summary` -> `200 OK` (`total_collected_paise: 0`, `total_utilized_paise: 0`, `total_remaining_paise: 0`)
  - `GET /api/v1/admin/overview` (unauthenticated) -> `401` (RBAC/JWT gate verified live without DB writes)
- **Local Automated Backend Suite (SQLite / Mocked Storage):**
  - `python -m ruff check .` -> Passed
  - `python -m ruff format --check .` -> Passed (`83` files formatted)
  - `python -m pytest -v` -> **`48 passed`**

---

## 7. Remaining Approvals / Out-of-Scope Actions

- **Data Transfer / Seeding:** `scripts/migrate_to_supabase.py` was **not** executed (`PENDING USER APPROVAL` — production/data transfer rule).
- **APK (`bwp_mobile`), Render Deploy, Git Commit/Push:** Untouched per strict instructions (`PENDING USER APPROVAL`).
