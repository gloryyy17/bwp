# BWP Master Execution Audit (Phase 1)

**Date:** 2026-12-21  
**Workspace:** `C:\Users\pimpa\Downloads\BWP`  
**Git Branch:** `pratham` (HEAD `4911b83`, synced with `origin/pratham`)  
**Supabase Project Reference:** `scwaolrnqowcuzjnebdt`  
**Alembic Repository Head:** `b6c4a9d21f70`

---

## 1. Existing Architecture Inventory

- **Backend (`app/`)**: FastAPI + SQLAlchemy 2.0 + `psycopg` v3 + Pydantic v2 + `pydantic-settings`.
  - Routers mounted under `/api/v1`: `auth`, `referrals`, `kyc`, `causes`, `donations`, `payments`, `admin`, `mock`, `media`, plus `GET /health` and `/static`.
  - Append-only enforcement on `ledger_entries` (PostgreSQL trigger `trg_ledger_entries_immutable` + SQLAlchemy ORM listeners + `CHECK` constraints) and `audit_events` (`4e2d9a1c7f31`).
  - Encrypted KYC object storage (`app/services/kyc_storage.py`) using AES-256-GCM envelope encryption into Supabase Storage bucket `kyc-documents`.
- **Admin Dashboard (`admin-web/`)**: React 19 + TypeScript + Vite 7 + Vitest 3.
  - Pages: `LandingPage`, `LoginMfaPage`, `OverviewPage`, `KycReviewPage`, `CausesEditorPage`, `UsersPage`, `ReferralsPage`, `LedgerPage`, `AuditLogPage`.
- **Databases & Tools**:
  - Local source PostgreSQL 19.0 (`SOURCE_DATABASE_URL` in `.env.dev`) at Alembic revision `900c98342389` (23 tables, non-empty dev data).
  - Target Supabase PostgreSQL 17.12 (`DATABASE_URL` in `.env.dev`, Session Pooler `aws-1-eu-west-1.pooler.supabase.com:5432`) at empty schema (0 tables, `alembic_version = None`).
  - Direct connection (`db.scwaolrnqowcuzjnebdt.supabase.co:5432`) also reachable on this network over IPv6 + TLS.
  - pgAdmin 4 installed (`C:\Program Files\pgAdmin 4`) with `BWP Local` and Supabase pooler servers registered in `pgadmin4.db`.
- **Mobile (`bwp_mobile/`)**: Present on disk (gitignored); intentionally not inspected or modified during Phase 1.

---

## 2. Verified Gaps & Issues Identified

### A. Backend & API Contract Gaps
1. **Custom Referral Code Mismatch (`POST /api/v1/referrals/codes`)**:
   - `admin-web/src/api/client.ts` sends `{ custom_code: string | null }` from `ReferralsPage.tsx`, but `app/api/v1/referrals.py` (`generate_referral_code`) takes no payload and ignores `custom_code`.
2. **Missing Transparency Endpoint (`GET /api/v1/transparency/summary`)**:
   - Declared in `admin-web/src/api/client.ts` (`getTransparencySummary()`), but no `/api/v1/transparency/summary` route exists in `app/api/v1/`.
3. **Cause List Filtering (`GET /api/v1/causes`)**:
   - `include_all` parameter in `app/api/v1/causes.py` is currently a no-op (`_ = include_all`), returning paused/closed causes to public unauthenticated callers unless `status_filter=ACTIVE` is passed explicitly.
4. **Cause Media Persistence on Ephemeral Hosts (Render)**:
   - `app/services/media_storage.py` writes uploaded cause banner images to local `uploads/` disk (`/api/v1/media/{filename}`), which will be lost across Render container restarts unless backed by persistent storage or Supabase Storage.

### B. Admin Dashboard (`admin-web/`) Gaps
1. **Logout Does Not Revoke Refresh Token**:
   - `LoginMfaPage.tsx` discards `refresh_token` returned by `/auth/login`, and `App.tsx` `onLogout` only clears React state without calling `POST /api/v1/auth/logout`.
2. **Unused `GET /api/v1/admin/statistics` & Missing Donations / Contributions View**:
   - Backend provides `GET /api/v1/admin/statistics`, `GET /api/v1/donations/intents`, and cause utilization reports, but `admin-web` lacks a **Donations & Contributions** management view and monthly donation/contribution statistics display.
3. **Missing Search & Pagination Controls**:
   - `UsersPage.tsx`, `KycReviewPage.tsx`, `ReferralsPage.tsx`, `LedgerPage.tsx`, and `AuditLogPage.tsx` load static slices without client/server search or pagination controls.
4. **Terminology Consistency**:
   - `UsersPage.tsx` / `OverviewPage.tsx` / `KycReviewPage.tsx` can standardize Donor/Donation/Contribution terminology where referring to donor accounts and fund contributions.
5. **Responsive Mobile Sidebar**:
   - `admin-web/src/styles.css` needs verification/polish at narrow viewports so sidebar and tables remain usable without horizontal overflow.

### C. Database, Migration & Security Gaps
1. **Schema Drift Between Local PG & Supabase**:
   - Local `SOURCE_DATABASE_URL` is at `900c98342389` (missing 4 migrations up to `b6c4a9d21f70`), while Supabase `DATABASE_URL` has 0 tables (migrations pending explicit user approval).
2. **CI Coverage**:
   - `.github/workflows/ci.yml` targets only `main` and does not run `admin-web` tests/build (`npm test && npm run build`).
3. **Deployment Configuration**:
   - No `render.yaml` Blueprint exists yet for Render backend + `admin-web` static site deployment, and no Render URLs are live yet.
4. **KYC Legacy Residue**:
   - Legacy `POST /api/v1/kyc/submissions` (reference-only) remains alongside `POST /api/v1/kyc/submissions/upload`. Pre-lockdown `dummmy.pdf` exists in `kyc-documents` (now private `public: false`).

---

## 3. Baseline Test Status (Phase 1 Start)
- **Backend Ruff (`ruff check .` & `ruff format --check .`)**: Passed (80 files).
- **Backend Pytest (`pytest -q`)**: Passed (45 tests, SQLite in-memory + mocked Supabase transport).
- **Admin Web (`npm test && npm run build`)**: Passed (12 Vitest tests + `tsc -b && vite build`).
- **Database Connections (`check_db_connections.py`)**: Local PG 19.0 (`SELECT 1` PASS) and Supabase PG 17.12 (`SELECT 1` PASS).
