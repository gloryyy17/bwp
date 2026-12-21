# Team Handover

## Project Contents

- FastAPI backend
- SQLAlchemy/Alembic database layer
- Supabase integration
- Secure KYC upload and review
- React Admin Dashboard
- Backend and frontend test suites
- Migration and connection-check scripts

## What Is Implemented

- Registration, login, refresh, logout and profile retrieval
- Authenticated profile update
- JWT and refresh-token handling
- RBAC and account suspension
- KYC encrypted upload and secure SUPER_ADMIN download
- KYC review, audit events and status history
- Causes, donations, payments, ledger and admin data APIs
- React admin pages for real backend endpoints

## What Is Not Implemented

- Dedicated application submission/status model
- Production migration execution
- Verified backup and restore
- Android APK integration
- Legacy KYC body migration

## Developer Workflow

1. Read `docs/architecture.md`.
2. Configure a local PostgreSQL database from `.env.dev.example`.
3. Run the backend setup and tests.
4. Run the Admin Dashboard.
5. Review `docs/api-reference.md` and OpenAPI.
6. Use isolated synthetic data only.
7. Obtain separate approval before production operations.

## No-Production-Change Rules

Do not run migrations, transfer data, back up or restore production databases, revoke refresh tokens, modify Storage, deploy or change credentials without explicit approval.
