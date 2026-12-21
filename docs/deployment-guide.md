# Deployment Guide

No deployment was performed.

## Backend

Configure production environment variables through the hosting provider. Required values include:

- `ENVIRONMENT=production`
- `DATABASE_URL`
- `SECRET_KEY`
- `ALLOWED_ORIGINS`
- `SUPABASE_URL`
- `SUPABASE_SECRET_KEY`
- `KYC_ENCRYPTION_KEY`

Build and start commands must be reviewed against the target host. Run Alembic migrations only after backup and staging approval.

## Admin

Build with `npm run build` and serve `admin-web/dist/`. Configure `VITE_API_BASE_URL` to the deployed FastAPI `/api/v1` URL.

## Remaining Approval Gates

- Production database migration
- Production data transfer
- Production backup creation
- Restore testing
- Refresh-token revocation
- KYC legacy document migration
- Storage bucket changes
