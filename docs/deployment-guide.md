# Deployment Guide

Render deployment Blueprint is prepared in `render.yaml` (`autoDeploy: false`). No live deployment has been triggered yet.

## Backend (`bwp-backend` on Render)

- **Build command**: `pip install .`
- **Start command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips='*'`
- **Health check path**: `/health`

Configure these production environment variables in Render (never commit real values):

- `ENVIRONMENT=production`
- `MOCK_MODE=false`
- `DATABASE_URL` (Supabase PostgreSQL Session Pooler URL with `?sslmode=require` — Render requires IPv4-compatible pooler)
- `SECRET_KEY` (>= 32-char random secret)
- `ALLOWED_ORIGINS` (exact deployed Admin Dashboard HTTPS origin, e.g. `https://bwp-admin-web.onrender.com`)
- `SUPABASE_URL` (`https://scwaolrnqowcuzjnebdt.supabase.co`)
- `SUPABASE_SECRET_KEY` (`sb_secret_...`)
- `KYC_ENCRYPTION_KEY` (base64-encoded 32-byte key)
- `PAYMENT_WEBHOOK_SECRET` (optional until live gateway webhooks are enabled)

Run Alembic migrations manually only after backup verification and explicit production approval (never in Render build/start hooks).

## Admin Dashboard (`bwp-admin-web` Static Site on Render)

- **Root directory**: `admin-web`
- **Build command**: `npm ci && npm run build`
- **Publish directory**: `dist`
- **SPA rewrite**: `/*` -> `/index.html`
- **Environment variable**: `VITE_API_BASE_URL=https://<your-backend-service>.onrender.com/api/v1`

## Remaining Approval Gates

- Render account authentication & live service deployment (`bwp-backend` + `bwp-admin-web`)
- Optional seeding / bootstrap of initial `SUPER_ADMIN` and cause records in `scwaolrnqowcuzjnebdt` (currently clean with `0` application rows per Option B)
- APK rebuild pointing `BWP_API_BASE_URL` to the deployed Render backend URL (final phase)
