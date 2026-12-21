# Buddhist Welfare Program (BWP) — Backend API

Centralized Python/FastAPI backend for the Buddhist Welfare Program (BWP), a referral-based, KYC-reviewed donation platform.

## Main Features

- Donor registration and JWT authentication
- Refresh-token rotation and OTP challenge support
- Server-side role-based access control
- Authenticated profile retrieval and updates
- KYC metadata submission and encrypted document upload
- SUPER_ADMIN KYC review and secure document download
- Cause, referral, donation, payment, ledger and audit workflows
- React Admin Dashboard backed by real FastAPI endpoints

## Tech Stack

- **Python** 3.11+
- **FastAPI** + **Uvicorn**
- **PostgreSQL** + **SQLAlchemy 2.0** + **psycopg (v3)**
- **Alembic** for schema migrations
- **Pydantic v2** + **pydantic-settings**
- **Pytest** + **httpx** + **Ruff**
- **React 19** + **TypeScript** + **Vite** + **Vitest**

## Documentation

- [Architecture](docs/architecture.md)
- [Backend setup](docs/backend-setup.md)
- [Admin Dashboard](docs/admin-dashboard.md)
- [Database and migrations](docs/database-and-migrations.md)
- [Supabase setup](docs/supabase-setup.md)
- [KYC security](docs/kyc-security.md)
- [API reference](docs/api-reference.md)
- [Future APK integration](docs/apk-api-integration-guide.md)
- [Testing](docs/testing-guide.md)
- [Deployment](docs/deployment-guide.md)
- [Team handover](docs/team-handover.md)

## Current Implementation Status

Verified for the repository:

- Backend tests: 45 passed
- Admin Dashboard tests: 12 passed
- Admin production build: passed
- Ruff lint and formatting: passed
- Local and Supabase read-only `SELECT 1`: passed
- Alembic repository head: `b6c4a9d21f70`

Pending separate authorization or implementation:

- Production migration
- Production data transfer
- Backup creation and restore validation
- Legacy KYC document migration
- Dedicated application submission/status API
- Android APK integration
- Automatic deployment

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
   Update `DATABASE_URL` and `SECRET_KEY` in `.env.dev`. `PAYMENT_WEBHOOK_SECRET` is optional;
   webhook requests return `503` while it is unset.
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

## Supabase PostgreSQL Migration

The backend uses `DATABASE_URL` for its PostgreSQL connection. For Supabase, use the connection
string shown by the project's **Connect** panel and require TLS with `sslmode=require`. The
one-time migration command also needs `SOURCE_DATABASE_URL`, which must point to the existing
PostgreSQL database. Keep both values in a private local environment; never commit them or send
them in chat. `SOURCE_DATABASE_URL` is migration-only and must not be configured on Render.

After setting both variables in `.env.dev`, run:

```powershell
python scripts/migrate_to_supabase.py
```

The command is deliberately guarded. It checks the destination project reference and active TLS,
reads the source in a read-only repeatable-read transaction, checks its Alembic revision, and
refuses an unknown source schema or a partial/unexpected destination. It applies the Alembic
upgrade to `head`, copies rows in foreign-key order without updating or deleting source data, and
validates shared source/target column contents with row counts and SHA-256 digests. It verifies
tables, columns, primary/foreign keys, indexes, unique/check constraints, FastAPI `/health`, and a
transactional database write/read probe. A populated destination is never overwritten; matching
data is recognized and not copied a second time. If any safety check fails, resolve it before
retrying rather than manually dropping tables.

The copy moves database rows only. It does not copy files from Supabase Storage or other external
object stores. Existing KYC metadata rows in the source database are copied as database records;
the secure KYC Storage bucket and encryption key are configured and verified separately below.

## Render Deployment

Create a Render **Web Service** for the existing backend. Configure these environment variables in
Render's Environment settings; use values from Supabase and your deployed frontend origins rather
than copying credentials into the repository:

| Variable | Value / purpose |
|---|---|
| `ENVIRONMENT` | `production` |
| `DATABASE_URL` | Supabase Connect PostgreSQL URL, using the session pooler if required by Render networking, with `sslmode=require` |
| `SECRET_KEY` | Unique random secret, at least 32 characters |
| `JWT_ALGORITHM` | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` (or your chosen policy) |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `30` (or your chosen policy) |
| `ALLOWED_ORIGINS` | Comma-separated, exact HTTPS origins for the deployed admin and end-user web clients; no wildcard |
| `MOCK_MODE` | `false` |
| `SUPABASE_URL` | `<SUPABASE_PROJECT_URL>` |
| `SUPABASE_SECRET_KEY` | Current backend-only Supabase secret API key (`sb_secret_...`) |
| `KYC_ENCRYPTION_KEY` | Base64-encoded random 32-byte key; keep a protected offline backup |
| `KYC_MAX_FILE_SIZE_BYTES` | `10485760` |
| `PAYMENT_WEBHOOK_SECRET` | Optional; required only when payment webhooks are enabled |

Generate the backend and KYC encryption secrets locally; do not reuse them or put them in Git:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
python -c "import base64,secrets; print(base64.b64encode(secrets.token_bytes(32)).decode())"
```

Use the following Render commands:

```text
Build: pip install .
Pre-deploy: alembic upgrade head
Start: uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips='*'
Health check path: /health
```

Set the start command only when the backend cannot be reached except through Render's trusted
proxy. If another route can bypass Render's proxy, restrict trusted forwarded-header IPs instead
of trusting all IPs. After deployment, verify `/health`, then run
`python scripts/configure_supabase_kyc_bucket.py` from a private operator environment to create or
verify the private KYC bucket. Do not run that command against an existing public bucket; inspect
and resolve its access policy first. If the migrated database has no SUPER_ADMIN, provision one
only from a private operator shell using `python scripts/create_admin.py --confirm-production`.
Never expose that provisioning command as a public endpoint.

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

## Admin Console Integration

The web admin signs in with `POST /api/v1/auth/login` and loads the authenticated profile from
`GET /api/v1/auth/me`. The web console accepts only `SUPER_ADMIN` accounts; backend API access
continues to follow each endpoint's role checks. Login currently uses email and password; the
separate OTP endpoints are not enforced as login MFA.

An authenticated user may update permitted profile fields with `PATCH /api/v1/auth/me`.
The endpoint accepts optional `full_name` and `phone` values, rejects duplicate phone numbers,
and records profile changes in the audit log. Registration and other identity fields retain their
existing validation rules.

The dashboard data endpoints are `GET /api/v1/admin/overview`, `/statistics?months=6`, `/users`,
and `/referrals`. Statistics include monthly verified donation credits, refunds, and verified fund
utilization for a 3–12 month range.
Cause management uses `GET/POST /api/v1/causes`, `PATCH /api/v1/causes/{id}`,
`PUT /api/v1/causes/{id}/translations`, and the impact-example and utilization-report endpoints.
Banner images upload through `POST /api/v1/media/upload` (PNG, JPEG, or WEBP, up to 5 MB) and are
served from the backend's local `uploads/` directory, which must be persisted in deployments.
Audited funding changes use `POST /api/v1/admin/causes/{id}/funds`; reductions cannot erase donor
contributions or verified organization utilization reports.
Super Admins use `GET /api/v1/kyc/queue`, `GET /api/v1/kyc/submissions/{id}`, and
`POST /api/v1/kyc/submissions/{id}/review` to review KYC submissions. Only SUPER_ADMIN accounts
can approve, reject, or request corrections, and verify or reject utilization reports.
Donation certificates are generated by
`GET /api/v1/payments/attempts/{id}/certificate.pdf` for the donating user or an admin, only after
payment verification and while no successful refund exists. Standard donation receipts are
available separately at `GET /api/v1/payments/attempts/{id}/receipt.pdf` under the same access
rules. Neither PDF claims tax exemption. The local sample-data role preview has been removed from
the web console.

For a fresh database, run `python scripts/create_admin.py` after applying migrations. In
production, run it only from a private operator shell with
`python scripts/create_admin.py --confirm-production`, then enter the requested confirmation
phrase. It prompts for the administrator's name, email, and password, refuses to create another
initial SUPER_ADMIN if one already exists, and never exposes provisioning through a public
endpoint.

## KYC Document Protection

The secure upload endpoint is `POST /api/v1/kyc/submissions/upload` and accepts authenticated
`multipart/form-data` with a `file` field and a `document_type` field. For existing clients, it
also accepts raw PDF, JPEG, or PNG bytes with `document_type` as a query parameter. Multipart
request size is bounded and parsed in memory; temporary upload data is closed after processing.
The backend validates the file signature and encrypts each file with AES-256-GCM before uploading
ciphertext to the private Supabase Storage bucket `kyc-documents`. Configure `SUPABASE_URL`,
`SUPABASE_SECRET_KEY`, and `KYC_ENCRYPTION_KEY` in the backend environment; uploads fail
closed with `503` until they are configured. Use a new `sb_secret_...` API key, not the legacy
`service_role` JWT. The key is sent only in Supabase's `apikey` header and must never be placed
in source control or sent to the browser. The base64-encoded 32-byte encryption key is also
backend-only. Generate an
encryption key locally with:

```powershell
python -c "import base64,secrets; print(base64.b64encode(secrets.token_bytes(32)).decode())"
```

In Render, set the three values under the backend service's Environment settings. Use the
project URL supplied by Supabase; add the Supabase secret API key and
generated encryption key as secret values, not in this file. To create and verify the bucket as private, run
`python scripts/configure_supabase_kyc_bucket.py` from a private operator environment with those
variables set. The setup command refuses to use an existing public bucket.
Keep a protected offline backup of the encryption key; losing it makes encrypted documents
unrecoverable. The Supabase service-role key bypasses Storage RLS, so it must remain backend-only;
the backend's existing authentication and SUPER_ADMIN checks gate document retrieval. No public
or signed document URLs are returned.

`GET /api/v1/kyc/submissions/{id}/document` requires a SUPER_ADMIN bearer token and streams the
document through the backend with no-cache headers. Production requests must reach Uvicorn with
the original HTTPS scheme preserved by the trusted reverse proxy. For a Render web service whose
origin is reachable only through Render's proxy, set the start command to:

```text
uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips='*'
```

Do not trust forwarded headers from all IPs if clients can bypass the hosting proxy. The API
rejects requests it sees as HTTP and sends an HSTS header on accepted production responses.

Existing `POST /api/v1/kyc/submissions` submissions contain only a document reference and are not
encrypted by this flow. A client-provided reference is not proof that a document exists or belongs
to the submitter; legacy submissions without secure document metadata cannot be approved through
the review API. Keep those references intact while locating and validating their original files.
Do not treat KYC as production-ready until the authorized user client is integrated, the
`alembic upgrade head` migration is applied to the intended database, and Supabase settings are
verified in isolated staging. Never use real identity documents for initial tests.
The follow-up migration preserves the prior key-reference values as legacy metadata; those old
objects are not automatically copied or decrypted by the Supabase adapter.

Supabase Free currently includes 1 GB file storage and 5 GB each of egress and cached egress; free
projects can pause after one week of inactivity and do not include automatic database backups.
Keep usage below the published quotas and do not upgrade the project without approval. These limits
make Free a zero-subscription option, not a backup or availability guarantee.
See [Supabase pricing](https://supabase.com/pricing) and
[private bucket behavior](https://supabase.com/docs/guides/storage/buckets/fundamentals).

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
