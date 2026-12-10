# Buddhist Welfare Program (BWP) — Backend API

Centralized Python/FastAPI backend for the Buddhist Welfare Program (BWP), a referral-based, KYC-reviewed donation platform.

## Tech Stack

- **Python** 3.11+
- **FastAPI** + **Uvicorn**
- **PostgreSQL** + **SQLAlchemy 2.0** + **psycopg (v3)**
- **Alembic** for schema migrations
- **Pydantic v2** + **pydantic-settings**
- **Pytest** + **httpx** + **Ruff**

## Local Setup

1. **Create and activate a virtual environment**:
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # Linux / macOS:
   source .venv/bin/activate
   ```

2. **Install runtime and development dependencies**:
   ```bash
   pip install -e ".[dev]"
   ```

3. **Configure environment variables**:
   ```bash
   cp .env.dev.example .env.dev
   ```
   Update `DATABASE_URL`, `SECRET_KEY`, and `PAYMENT_WEBHOOK_SECRET` in `.env.dev`.
   `app/core/config.py` resolves `ENV_FILE` (or `.env.dev` / `.env.test` / `.env.prod` based on `ENVIRONMENT`, falling back to `.env`), and real OS environment variables always override file values.

4. **Start PostgreSQL and create the database**:
   ```sql
   CREATE USER bwp_user WITH PASSWORD 'bwp_password';
   CREATE DATABASE bwp_db OWNER bwp_user;
   ```

5. **Apply Alembic migrations**:
   ```bash
   alembic upgrade head
   ```

## Running the Server

### Standard Development Server
```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### Local Mock Server (`MOCK_MODE=true`)
For Person B (Frontend) and Person C (Mobile) contract integration without live payment provider credentials:
```powershell
# PowerShell:
$env:ENV_FILE=".env.dev.example"; $env:MOCK_MODE="true"; python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
```bash
# Linux / macOS:
ENV_FILE=.env.dev.example MOCK_MODE=true uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### Endpoint Behavior in `MOCK_MODE`

| Endpoint | Behavior | Database Required |
|---|---|---|
| `GET /health` | Executes `SELECT 1` against PostgreSQL | Yes |
| `GET /api/v1/mock/status` | Returns mock mode metadata & endpoint map (`MOCK_MODE=true` only) | No |
| `GET /api/v1/mock/causes` | Returns sample `Cause` contract items (`MOCK_MODE=true` only) | No |
| `GET /api/v1/mock/kyc/status` | Returns sample `KYCStatus` payload (`MOCK_MODE=true` only) | No |
| `POST /api/v1/mock/donations/preview` | Validates donation preview in `paise` with no payment/ledger writes | No |

When `MOCK_MODE=false` or `ENVIRONMENT=production`, `/api/v1/mock/*` endpoints return `HTTP 403` while keeping the OpenAPI schema stable.

## Ledger Append-Only Enforcement

`ledger_entries` enforces immutability at three layers:
1. PostgreSQL `BEFORE UPDATE OR DELETE` trigger (`trg_ledger_entries_immutable` -> `prevent_ledger_mutation()`).
2. SQLAlchemy ORM `before_update` and `before_delete` event listeners on `LedgerEntry`.
3. Database `CHECK` constraints enforcing positive `amount_paise`, `REVERSAL` references to `original_entry_id`, non-empty `adjustment_reason` on `ADJUSTMENT`, and `ON DELETE RESTRICT` foreign keys.

## Verification & Tooling

- **Lint & Format**:
  ```bash
  ruff check .
  ruff format --check .
  ```
- **Run Tests**:
  ```bash
  pytest -v
  ```
- **Export OpenAPI Schema (`docs/openapi.json`)**:
  ```bash
  python scripts/export_openapi.py
  ```
