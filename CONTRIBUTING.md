# Contributing

## Scope

Use focused changes for the FastAPI backend or React Admin Dashboard. Do not modify mobile/APK files.

## Local Verification

```powershell
.\\.venv\\Scripts\\python.exe -m pytest -q
.\\.venv\\Scripts\\ruff.exe check .
.\\.venv\\Scripts\\ruff.exe format --check .
cd admin-web
npm test
npm run build
git diff --check
```

## Safety

- Never commit `.env*` files containing real credentials.
- Never commit database dumps or KYC documents.
- Use synthetic identity documents in tests.
- Do not run production migrations or data transfers.
- Do not stage or commit secrets.

## Review Checklist

- Explain any change to authentication or RBAC.
- Add or update tests.
- Update relevant documentation.
- Preserve existing uncommitted work.
