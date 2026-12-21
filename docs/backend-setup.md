# Backend Setup

## Prerequisites

- Python 3.11 or newer
- PostgreSQL
- A Python virtual environment

## Setup

```powershell
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install -e ".[dev]"
Copy-Item .env.dev.example .env.dev
```

Set private values in `.env.dev`. Never commit `.env.dev`.

Start PostgreSQL and initialize or migrate the configured database only according to the approved local workflow:

```powershell
alembic upgrade head
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Do not run migrations against production without separate authorization.

## Verification

```powershell
python check_db_connections.py
python -m pytest -q
.\\.venv\\Scripts\\ruff.exe check .
.\\.venv\\Scripts\\ruff.exe format --check .
```

The health endpoint is `GET /health` and requires a working database `SELECT 1`.
