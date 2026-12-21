# BWP Architecture

## Runtime Flow

```text
Android APK (future)
  -> FastAPI HTTPS API
  -> SQLAlchemy / PostgreSQL
  -> Supabase PostgreSQL

Admin browser
  -> React Admin Dashboard
  -> FastAPI REST API

FastAPI
  -> AES-256-GCM encryption
  -> Supabase private `kyc-documents` bucket
```

The Android mobile application is not currently part of this repository workflow and was not inspected or modified.

## Components

- **FastAPI backend:** authentication, RBAC, KYC, causes, donations, payments, audit and admin APIs.
- **SQLAlchemy models:** PostgreSQL persistence and database constraints.
- **Alembic:** schema migration history.
- **Supabase PostgreSQL:** intended production database.
- **Supabase Storage:** private encrypted KYC object storage.
- **React Admin:** operational dashboard for users, causes, referrals, ledger, audit and KYC review.

## Security Boundaries

- JWT access tokens and rotating refresh-token hashes.
- Server-side role checks for admin operations.
- SUPER_ADMIN-only document access and KYC decisions.
- KYC plaintext is encrypted locally before Storage upload.
- The backend never returns public or signed KYC document URLs.
- Audit events record security and workflow actions.

## Current Limitation

No dedicated user-application model or application submission API is present. The existing workflow has registration, profile management, KYC submission, donation intents and KYC review, but a separate application record must not be assumed until implemented and documented.
