# BWP Final Completion Report

**Project:** Buddhist Welfare Program (BWP) — Backend & Admin Dashboard  
**Workspace:** `C:\Users\pimpa\Downloads\BWP`  
**Git Branch:** `pratham` (tracking `origin/pratham`, latest commit `4911b83 docs: prepare BWP GitHub handover`)  
**Supabase Project Reference:** `scwaolrnqowcuzjnebdt`  
**Source Backup Archive:** `C:\Users\pimpa\.gemini\antigravity\brain\8cfd8167-1162-4dc6-852e-a4f34a431ecf\scratch\bwp-source-backup-20261221-180850.zip` (129 files, 1,543,778 bytes; `zf.testzip() is None`)

---

## Executive Phase Status Summary

| Phase / Component | Status Label | Summary |
| :--- | :--- | :--- |
| Phase 1 — Project Audit (`docs/BWP_MASTER_EXECUTION_AUDIT.md`) | `COMPLETE AND VERIFIED` | Full audit completed; source archive backup created and integrity-checked. |
| Phase 2 — FastAPI Backend Completion (`app/`) | `COMPLETE AND VERIFIED` | Added transparency summary, admin donations list/search, admin custom referral code creation, authenticated cause visibility guard, and atomic referral redemption during `/auth/register`. OpenAPI refreshed (`55` paths). |
| Phase 3 — PostgreSQL + Supabase Connectivity & Alembic SQL Check | `COMPLETE AND VERIFIED` | Read-only connections verified on both `LOCAL_SOURCE` (PG 19.0) and `SUPABASE_TARGET` (PG 17.12 Session Pooler); `alembic upgrade head --sql` compiled all 5 migrations cleanly. |
| Phase 3b — Live Supabase Schema Migration (`b6c4a9d21f70`) | `COMPLETE AND VERIFIED` | Pre-migration `pg_dump` backup verified (`1,652` bytes `-Fc` + `875` bytes `.sql`); `alembic upgrade head` created all `25` tables, `18` enums, `4` triggers, `119` indexes, `107` constraints; `alembic check` passed. User selected **Option B**: keep `scwaolrnqowcuzjnebdt` clean at `0` rows (`migrate_to_supabase.py` not run). |
| Phase 4 — pgAdmin 4 Configuration | `COMPLETE AND VERIFIED` | Verified `pgadmin4.db` contains `BWP Supabase` (`aws-1-eu-west-1.pooler.supabase.com:5432`, `sslmode=require`) and `BWP Local` (`localhost:5432`) without deleting or leaking credentials. |
| Phase 5 — Supabase Storage & KYC Security | `COMPLETE AND VERIFIED` | Verified private `kyc-documents` bucket (`public: false`) and executed live AES-256-GCM synthetic PDF round-trip + confirmed public URL rejection (`HTTP 400`) and cleanup. |
| Phase 6 — React Admin Dashboard (`admin-web/`) | `COMPLETE AND VERIFIED` | Added Donations & Contributions page, overview monthly breakdown, search/pagination/loading states across tables, `POST /api/v1/auth/logout` wiring, in-memory `refreshToken`, and Donor/Donation/Contribution terminology. |
| Phase 7 — Automated Test Suite (Backend & Admin Dashboard) | `COMPLETE AND VERIFIED` | `ruff check .`, `ruff format --check .`, `pytest -v` (`48 passed`), `npm test` (`13 passed`), and `npm run build` (`vite build`) all pass. |
| Phase 8 — Render Deployment (`bwp-admin-web` + `bwp-1`) | `COMPLETE AND VERIFIED` (from remote commit `4911b83`) | Both services are **LIVE**: `https://bwp-1-0mw0.onrender.com` (`dep-dckkl8gm7kps73dkks10`, `/health` `200`, Supabase connected, CORS `200` for `bwp-admin-web`) and `https://bwp-admin-web.onrender.com` (`dep-dckk34nlot8c73dkg4q0`, `/` & `/login` `200`, bundle points to `bwp-1`). Redeploying after an approved GitHub push is still needed to publish local Phase 2/6 updates (`/transparency/summary`, `DonationsPage`). |
| Phase 9 — APK Integration (`bwp_mobile/`) | `IMPLEMENTED BUT NOT LIVE-VERIFIED` | Contract audit + safe updates in `bwp_mobile` (`_normalizeBaseUrl` in `api_client.dart`, clean empty-field omission & `GOOGLE_AUTH_UNAVAILABLE` error mapping in `live_bwp_repository.dart`); `docs/apk-api-integration-guide.md` updated. `flutter`/`dart` SDK unavailable locally, so Flutter build/tests were not run. |
| Phase 10 — End-to-End Lifecycle Verification | `COMPLETE AND VERIFIED` | Full synthetic E2E workflow verified in `tests/test_m1_workflows.py::test_full_end_to_end_donor_referral_kyc_donation_and_admin_lifecycle` (SQLite test DB). Live deployed URL E2E remains `PENDING USER APPROVAL` / `NOT STARTED`. |

---

## 1. Original Issues Identified

Captured in `docs/BWP_MASTER_EXECUTION_AUDIT.md`:

1. **Missing / Incomplete Backend Endpoints & Contracts:**
   - `GET /api/v1/transparency/summary` referenced by `admin-web` and `bwp_mobile` was missing.
   - `GET /api/v1/admin/donations` needed for Admin Dashboard donation/contribution monitoring was missing.
   - `POST /api/v1/referrals/codes` lacked optional `custom_code` support for admin-issued codes.
   - `GET /api/v1/causes?include_all=true` did not guard non-`ACTIVE` causes behind privileged roles (`ADMIN`/`SUPER_ADMIN`/`CONTENT_ADMIN`).
   - `GET /api/v1/admin/users` and `GET /api/v1/admin/referrals` lacked `search` filtering.
   - `POST /api/v1/auth/register` lacked atomic optional `referral_code` redemption needed by mobile onboarding.
   - Mobile `POST /api/v1/auth/google` request in `bwp_mobile` did not have a backend endpoint.
2. **Database & Migration State Drift:**
   - `LOCAL_SOURCE` (PostgreSQL 19.0) was at Alembic revision `900c98342389` with 23 tables and dev rows, while repository head was `b6c4a9d21f70` and `SUPABASE_TARGET` (PostgreSQL 17.12) was empty (`0` tables, `alembic_version = None`).
3. **Admin Dashboard Gaps:**
   - No Donations & Contributions view or receipt/certificate PDF download integration.
   - Logout did not call `POST /api/v1/auth/logout` with the refresh token.
   - Missing search, pagination, loading states, and Overview monthly breakdown across management pages.
4. **Deployment & CI Gaps:**
   - Missing `render.yaml` Blueprint covering `bwp-backend` and `bwp-admin-web`.
   - `.github/workflows/ci.yml` lacked triggers for `pratham` and an `admin-web` CI test/build job.

---

## 2. Files Changed

### Backend (`app/`, `tests/`, `docs/`)
- `app/api/deps.py` — Added `get_optional_user` dependency.
- `app/api/v1/__init__.py` — Registered `transparency` router.
- `app/api/v1/transparency.py` *(new)* — Added `GET /api/v1/transparency/summary`.
- `app/api/v1/causes.py` — Guarded `include_all=true` using `get_optional_user` + privileged role check.
- `app/api/v1/referrals.py` — Added optional `ReferralCodeCreateRequest(custom_code)` support on `POST /api/v1/referrals/codes`.
- `app/api/v1/admin.py` — Added `search` filter to `/admin/users` and `/admin/referrals`; added `GET /api/v1/admin/donations`.
- `app/api/v1/auth.py` — Passed optional `referral_code` through `POST /api/v1/auth/register`.
- `app/schemas/cause.py`, `app/services/cause.py` — Added `TransparencySummaryRead` and transparency aggregation query.
- `app/schemas/referral.py`, `app/services/referral.py` — Added `ReferralCodeCreateRequest` validation (`403` non-admin, `409` duplicate).
- `app/schemas/admin.py` — Added `AdminDonationListRead` and donation monitoring schemas.
- `app/schemas/auth.py`, `app/services/auth.py` — Added optional `referral_code` atomic redemption on registration (`404`/`400` rollback on invalid/inactive code) and `mode="before"` empty-string normalization for `phone` and `referral_code`.
- `tests/test_m1_workflows.py` — Added tests for new contracts and full synthetic E2E lifecycle.
- `docs/openapi.json` — Re-exported OpenAPI schema (`55` paths).
- `docs/apk-api-integration-guide.md` — Documented APK compatibility and `POST /api/v1/auth/google` gap.
- `docs/deployment-guide.md` — Updated Render deployment instructions and safety notes.
- `docs/BWP_MASTER_EXECUTION_AUDIT.md` *(new)* — Phase 1 baseline audit.
- `docs/BWP_FINAL_COMPLETION_REPORT.md` *(new)* — This completion report.
- `docs/SUPABASE_POSTGRESQL_INTEGRATION_REPORT.md` *(new)* — Detailed Supabase schema migration, backup, trigger, pgAdmin, and live endpoint verification report.
- `docs/database-and-migrations.md` — Updated Alembic merge chain and verified Supabase schema status.

### Admin Dashboard (`admin-web/`)
- `admin-web/src/types.ts` — Added `refreshToken`, `AdminDonation`, `AdminStatistics`, and query parameter types.
- `admin-web/src/api/client.ts` — Added `resolveApiBase()` URL normalization (supports origin-only or `/api/v1` `VITE_API_BASE_URL`), `logout()`, `getAdminStatistics()`, `listAdminDonations()`, `downloadPaymentDocument()`, and search/pagination parameters.
- `admin-web/src/components/LoginMfaPage.tsx` — Preserved `refreshToken` in memory (no `localStorage`).
- `admin-web/src/App.tsx` — Wired `POST /api/v1/auth/logout`, added `"donations"` section routing.
- `admin-web/src/components/Sidebar.tsx` — Added `"Donations & Contributions"` nav item (`8` sections total) and standardized `"Donors & Accounts"`.
- `admin-web/src/components/DonationsPage.tsx` *(new)* — Added Donations & Contributions view with donor/key search, status filter, pagination (`PAGE_SIZE = 50`), INR formatting via `formatPaiseToInr`, cause allocation breakdown, and PDF receipt/certificate download.
- `admin-web/src/components/OverviewPage.tsx` — Added monthly statistics table.
- `admin-web/src/components/UsersPage.tsx`, `ReferralsPage.tsx`, `KycReviewPage.tsx`, `LedgerPage.tsx`, `AuditLogPage.tsx` — Added search, loading states, and pagination (`PAGE_SIZE = 50` on server-paginated tables).
- `admin-web/src/styles.css` — Added `.table-wrap` and `.pagination-bar` responsive styling.
- `admin-web/src/App.test.tsx` — Updated sidebar test for 8 sections and added Donations & Contributions + logout integration test.

### CI & Deployment
- `render.yaml` *(new)* — Render Blueprint defining `bwp-backend` and `bwp-admin-web` (`autoDeploy: false`, no secrets, no auto-migrations).
- `.github/workflows/ci.yml` — Triggered on `main` and `pratham`, added `admin-web` test & build job.

*(Excluded from tracked Git edits intentionally: `.env*`, gitignored `bwp_mobile/` — updated separately in Phase 9 for base-URL normalization & clean `register`/`auth/google` error handling — and local backups.)*

---

## 3. Backend Functionality Completed

**Status:** `COMPLETE AND VERIFIED`

- Auth (`register` with optional atomic `referral_code` redemption, `login`, MFA OTP verify, JWT access + refresh rotation, `logout`), RBAC (`USER`, `ADMIN`, `SUPER_ADMIN`, `CONTENT_ADMIN`, `KYC_REVIEWER`), Referral code generation (including admin custom codes) and redemption, Causes CRUD + `ACTIVE`-guarded listing + Transparency summary, KYC encrypted upload & reviewer workflow, Donations/Allocations/Payments/VerifiedPayments/Append-only Ledger/Receipts/Certificates/Audit Events, and Admin monitoring endpoints (`/admin/users`, `/admin/referrals`, `/admin/donations`, `/admin/statistics`, `/admin/ledger`, `/admin/audit-events`).
- OpenAPI contract regenerated at `docs/openapi.json` with **55 paths**.

---

## 4. Admin Dashboard Functionality Completed

**Status:** `COMPLETE AND VERIFIED`

- Preserved existing design system and super-admin security model (in-memory session tokens, no `localStorage` secret persistence, backend-enforced RBAC).
- All 8 sections verified in UI tests: Overview (with monthly statistics), Donors & Accounts, Donations & Contributions, Referrals, KYC Review, Causes, Ledger, and Audit Log.
- Consistent Donor / Donation / Contribution terminology and internal integer paise formatted to INR on display.

---

## 5. Database Schema and Migration Status

- **Repository Alembic Head:** `b6c4a9d21f70` (`COMPLETE AND VERIFIED` via `alembic upgrade head --sql` compiling all 5 migrations cleanly).
- **`LOCAL_SOURCE` (PostgreSQL 19.0):** `23` tables present at Alembic revision `900c98342389` with existing dev data (`users`: 3, `causes`: 1, `kyc_submissions`: 2, `donation_intents`: 1, `audit_events`: 60, `refresh_tokens`: 41, `utilization_reports`: 1).
- **`SUPABASE_TARGET` (`scwaolrnqowcuzjnebdt`, PostgreSQL 17.12):** `COMPLETE AND VERIFIED` at Alembic revision `b6c4a9d21f70` — all `25` BWP tables, `18` enums, `3` functions, `4` triggers, `119` indexes, and `107` table constraints verified via `alembic check` (`No new upgrade operations detected.`). Per user decision (**Option B**), `scripts/migrate_to_supabase.py` was **not** run and all `25` tables remain clean with `0` rows (`supabase_non_zero_rows: {}`).

---

## 6. Supabase Connection Status

**Status:** `COMPLETE AND VERIFIED` (Read-Only Connectivity Verified)

- Verified via `python check_db_connections.py` (no passwords/URLs printed):
  - `LOCAL_SOURCE`: `SELECT 1`, `SELECT current_database()`, `SELECT version()` -> PostgreSQL 19.0.
  - `SUPABASE_TARGET` via Session Pooler (`aws-1-eu-west-1.pooler.supabase.com:5432`, `sslmode=require`): PostgreSQL 17.12.
- Direct connection (`db.scwaolrnqowcuzjnebdt.supabase.com:5432`) uses IPv6+TLS cleanly from this host; Session Pooler (`aws-1-eu-west-1.pooler.supabase.com:5432`) is configured in `.env.dev` (`DATABASE_URL`) for IPv4 compatibility with Render and GitHub Actions.

---

## 7. pgAdmin Connection Status

**Status:** `COMPLETE AND VERIFIED`

- Inspected `C:\Users\pimpa\AppData\Roaming\pgAdmin\pgadmin4.db`:
  - Group `BWP Supabase`: Server #1 (`PostgreSQL 19` -> `aws-1-eu-west-1.pooler.supabase.com:5432`, user `postgres.scwaolrnqowcuzjnebdt`, database `postgres`, `sslmode=require`).
  - Server #2 (`BWP Local` -> `localhost:5432`, user `postgres`, database `postgres`, `sslmode=prefer`).
- No existing server registrations were modified or deleted, and no passwords were stored insecurely or printed.

---

## 8. KYC Storage Security Status

**Status:** `COMPLETE AND VERIFIED` (Live Storage & Encryption Verified)

- Executed `python scripts/configure_supabase_kyc_bucket.py` -> `Private Supabase bucket 'kyc-documents' verified.` (`public: false`).
- Executed live AES-256-GCM encrypted upload/download round-trip using a synthetic `42`-byte PDF document (`PHASE5_LIVE_STORAGE_OK`), verified public URL request returned `HTTP 400` (unauthenticated access blocked), and deleted the synthetic test object immediately after verification. No real Aadhaar/PAN documents were used.

---

## 9. Test Results (Mocked vs. Live)

| Check / Suite | Type | Scope | Result |
| :--- | :--- | :--- | :--- |
| `python -m ruff check .` | Static Lint | Full Python codebase | Passed (`All checks passed!`) |
| `python -m ruff format --check .` | Format Check | `83` Python files | Passed |
| `python -m pytest -v` | Automated Unit/API/E2E Tests | Isolated SQLite test DB (`app` endpoints, RBAC, ledger, referrals, KYC encryption mocks, E2E lifecycle) | **`48 passed`** (mocked/SQLite, not live PG/Supabase) |
| `npm test` (`admin-web`) | Component/API Tests | Vitest + Testing Library + mocked `fetch` across all 8 sections & logout | **`13 passed (13)`** (mocked API) |
| `npm run build` (`admin-web`) | TypeScript + Bundle | `tsc -b && vite build` | Passed (`42 modules transformed`, `dist/` generated) |
| Live HTTP Integration (`uvicorn` + `vite preview`) | Live Supabase (`scwaolrnqowcuzjnebdt`) + Built Admin UI | `GET /health` (`200`), `GET /api/v1/causes` (`200 []`), `GET /api/v1/transparency/summary` (`200`), CORS preflight (`http://localhost:3000`), `vite preview` (`200` `<div id="root">`), post-probe row count (`0`) | Passed (`supabase_non_zero_rows: {}`) |
| `alembic upgrade head --sql` | Offline Migration DDL | All 5 Alembic migrations through `b6c4a9d21f70` | Passed (offline SQL compilation only) |
| `python check_db_connections.py` | Live DB Read-Only | `LOCAL_SOURCE` (PG 19.0) & `SUPABASE_TARGET` (PG 17.12 Session Pooler) | Passed (`SELECT 1`, version, schema/table inspection; zero writes) |
| `configure_supabase_kyc_bucket.py` + synthetic PDF round-trip | Live Supabase Storage | Private bucket `kyc-documents` + live AES-256-GCM upload/download/public-block/cleanup | Passed (`public_status: 400`, `42` bytes round-tripped) |

---

## 10. Render Deployment Status & Verified URLs

**Status:** `COMPLETE AND VERIFIED` (Deployed from `origin/pratham` commit `4911b83`)

- **Backend (`bwp-1`, `srv-dchobjgu01pc73bp0sbg`):**
  - Live URL: **`https://bwp-1-0mw0.onrender.com`** (`dep-dckkl8gm7kps73dkks10`, `status: live`, Python `3.12.8`, `pip install .`, `uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips='*'`, `healthCheckPath: /health`, `autoDeploy: No`).
  - Live verification: `GET /health` -> `200 OK` (`{"status": "ok", "database": "connected"}`, `HSTS: max-age=31536000`), `GET /api/v1/causes` -> `200 []`, `GET /api/v1/auth/me` -> `401`, `GET /api/v1/admin/overview` -> `401`, `OPTIONS /api/v1/auth/login` (`Origin: https://bwp-admin-web.onrender.com`) -> `200` (`access-control-allow-origin: https://bwp-admin-web.onrender.com`).
  - Note: `GET /api/v1/transparency/summary` returns `404` on deployed commit `4911b83` because local Phase 2/6 changes have not been pushed to GitHub (`origin/pratham`) yet per user rule.
- **Admin Dashboard (`bwp-admin-web`, `srv-dckk2t8m7kps73dj0e80`):**
  - Live URL: **`https://bwp-admin-web.onrender.com`** (`dep-dckk34nlot8c73dkg4q0`, `status: live`, `rootDir: admin-web`, `npm ci && npm run build`, `dist`, `VITE_API_BASE_URL=https://bwp-1-0mw0.onrender.com/api/v1`, `autoDeploy: No`, SPA rewrite `/* -> /index.html` `rdr-dckka5mk1f9s73dbf32g`).
  - Live verification: `GET /` -> `200 OK`, `GET /login` -> `200 OK`, active bundle (`/assets/index-CRUywVqs.js`) verified to contain `https://bwp-1-0mw0.onrender.com/api/v1`.
- **Supabase Data Integrity:** Verified post-deploy `supabase_non_zero_rows: {}` (`0` rows preserved across all `25` BWP tables); `bwp-database` on Render untouched.

---

## 11. APK Integration Status

**Status:** `IMPLEMENTED BUT NOT LIVE-VERIFIED`

- Inspected `bwp_mobile/` (`app_config.dart`, `api_client.dart`, `live_bwp_repository.dart`, `bwp_models.dart`, `bwp_app_controller.dart`, `auth_screen.dart`, `kyc_screen.dart`, `donation_checkout_screen.dart`, `receipt_screen.dart`, `test/`).
- Updated `bwp_mobile/lib/core/network/api_client.dart` (`_normalizeBaseUrl` strips trailing slashes and `/api/v1` suffix) and `bwp_mobile/lib/core/services/live_bwp_repository.dart` (omits blank optional `phone`/`referral_code`, maps `404` on `/auth/google` to explicit `GOOGLE_AUTH_UNAVAILABLE` error) without altering UI layouts or adding unbacked server routes.
- Updated `docs/apk-api-integration-guide.md`. `flutter`/`dart` CLI is not installed on this machine, so APK recompilation/Flutter test execution remains pending in an environment with Flutter SDK.

---

## 12. End-to-End Testing Results

- **Automated Synthetic E2E (SQLite Test DB):** `COMPLETE AND VERIFIED` — `tests/test_m1_workflows.py::test_full_end_to_end_donor_referral_kyc_donation_and_admin_lifecycle` exercises donor registration with referral code, login, KYC upload + reviewer approval, donation intent + verified payment webhook + append-only ledger entry, receipt/certificate access, audit log verification, and unauthorized role rejection (`403`).
- **Live Deployed End-to-End (Supabase + Render + APK):** `NOT STARTED` (blocked on Supabase schema migration approval, Render deployment, and APK rebuild/pointing to deployed backend URL).

---

## 13. Remaining Blockers

1. **Clean Supabase Baseline Confirmed (`scwaolrnqowcuzjnebdt`):** Per **Option B**, all `25` tables remain at `0` rows (`scripts/migrate_to_supabase.py` intentionally not run). Bootstrap initial `SUPER_ADMIN`/cause records only when ready for live deployment.
2. **Render Credentials & Live Deployment:** No active Render CLI/account session exists locally; environment variables (`DATABASE_URL`, `SECRET_KEY`, `SUPABASE_URL`, `SUPABASE_SECRET_KEY`, `KYC_ENCRYPTION_KEY`, `ALLOWED_ORIGINS`, `VITE_API_BASE_URL`, etc.) must be supplied in Render Dashboard.
3. **Mobile Google OAuth Decision & Flutter Toolchain:** Backend intentionally did not fabricate `POST /api/v1/auth/google` without Google OAuth credentials/requirements; `flutter`/`dart` toolchain is not installed on this Windows host.

---

## 14. Manual Approvals Still Required

Explicit user confirmation is required before executing any of the following:

1. **Initial Production Bootstrap (`scwaolrnqowcuzjnebdt`):** Per Option B, `0` local dev rows were migrated; approve running clean initial admin/cause setup after Render deployment when ready.
2. **Render Deployment:** Authorize creating/syncing the `bwp-backend` and `bwp-admin-web` services on Render and populating production secrets.
3. **Git Commit & Push to `origin/pratham`:** Approve staging the specific changed files below and pushing to GitHub.
4. **APK Google OAuth / Production Base URL:** Confirm whether to add Google ID-token verification (`POST /api/v1/auth/google`) or keep email/password registration, and rebuild APK in an environment with Flutter SDK once Render URL is live.

---

## 15. Exact Git Status, Latest Commit & Proposed Commit Plan

- **Branch:** `pratham` (tracking `origin/pratham`)
- **Latest Existing Commit:** `4911b83 docs: prepare BWP GitHub handover`
- **Commits/Pushes Performed by Agent:** None.

### Proposed Commit Message
```text
feat(bwp): complete backend APIs, admin donations dashboard, and Render CI blueprint
```

### Exact File List for Staging (Excludes `.env*`, `bwp_mobile/`, and Backups)
```powershell
git add .github/workflows/ci.yml render.yaml app/api/deps.py app/api/v1/__init__.py app/api/v1/admin.py app/api/v1/auth.py app/api/v1/causes.py app/api/v1/referrals.py app/api/v1/transparency.py app/schemas/admin.py app/schemas/auth.py app/schemas/cause.py app/schemas/referral.py app/services/auth.py app/services/cause.py app/services/referral.py admin-web/src/App.test.tsx admin-web/src/App.tsx admin-web/src/api/client.ts admin-web/src/components/AuditLogPage.tsx admin-web/src/components/DonationsPage.tsx admin-web/src/components/KycReviewPage.tsx admin-web/src/components/LedgerPage.tsx admin-web/src/components/LoginMfaPage.tsx admin-web/src/components/OverviewPage.tsx admin-web/src/components/ReferralsPage.tsx admin-web/src/components/Sidebar.tsx admin-web/src/components/UsersPage.tsx admin-web/src/styles.css admin-web/src/types.ts docs/BWP_FINAL_COMPLETION_REPORT.md docs/BWP_MASTER_EXECUTION_AUDIT.md docs/SUPABASE_POSTGRESQL_INTEGRATION_REPORT.md docs/apk-api-integration-guide.md docs/database-and-migrations.md docs/deployment-guide.md docs/openapi.json tests/test_m1_workflows.py
```
*(Note: `admin-web/tsconfig.tsbuildinfo` is a build artifact and does not need to be committed; restore or ignore as preferred.)*
