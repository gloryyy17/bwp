# Testing Guide

## Backend

```powershell
.\\.venv\\Scripts\\python.exe -m pytest -q
.\\.venv\\Scripts\\ruff.exe check .
.\\.venv\\Scripts\\ruff.exe format --check .
```

Backend tests use an isolated in-memory SQLite database. Synthetic KYC data and in-memory Storage transports are used. They do not prove live Supabase Storage or production behavior.

## Admin Dashboard

```powershell
cd admin-web
npm test
npm run build
```

Tests mock backend responses and verify UI/API integration behavior. A passing build does not replace end-to-end testing against an authorized isolated API and database.
