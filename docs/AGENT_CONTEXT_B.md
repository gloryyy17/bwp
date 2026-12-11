# BWP Person B — Agent Context

## Scope
- **Assigned**:
  - **M3**: KYC backend (models, migration, submit/status/queue/review/decide endpoints, `is_kyc_approved()` helper)
  - **M4**: Causes + translated content (`en`/`mr`/`hi`), approved-only impact examples, seed 6 sample causes
  - **M7**: `admin-web` (React + TS): login + MFA, role-based sidebar, KYC review, cause/content editors, overview, users, referrals, read-only ledger, audit log
  - **M10**: PII-safe JSON logs, CI security scans, admin re-auth for sensitive actions
- **Out of Scope (Do Not Touch)**: auth, referrals, payments, `/mobile`.

## Rules
- Server-side role checks via existing auth dependency.
- KYC files in private bucket with 5-min presigned URLs; never logged.
- KYC fields configurable.
- Audit event for every admin decision.
- Money in `paise` (integer).
- Content in `en`, `mr`, `hi`.
- Synthetic data only.
- Tests for everything; reuse existing patterns; no new libraries without asking.

## Observed Repo Baseline (Branch `pratham`, commit `8fe08bb`)
- **Stack**: Python 3.11+, FastAPI, Uvicorn, PostgreSQL, SQLAlchemy 2.0, psycopg v3, Alembic, Pydantic v2, pydantic-settings, Pytest, httpx, Ruff.
- **OpenAPI**: `docs/openapi.json` (generated via `scripts/export_openapi.py`; no `openapi.yaml` or `docker-compose` present).
- **Auth / Roles**: `app/models/access.py` defines `Role`, `UserRole`, `RefreshToken`, `OTPVerification`, `OTPPurpose`. No auth dependency module exists in `app/` yet (M0 baseline only).
- **Config**: `app/core/config.py` loads `ENV_FILE` or `.env.{dev,test,prod}` / `.env`.

## Run & Test Commands
```powershell
# Dev server
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

# Mock server
$env:ENV_FILE=".env.dev.example"; $env:MOCK_MODE="true"; python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

# Migrations
alembic upgrade head

# Lint & format
ruff check .
ruff format --check .

# Tests
pytest -v

# Export OpenAPI
python scripts/export_openapi.py
```
