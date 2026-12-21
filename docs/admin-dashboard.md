# Admin Dashboard

The React dashboard is in `admin-web/`.

```powershell
cd admin-web
npm install
npm run dev
npm test
npm run build
```

Configure `VITE_API_BASE_URL` to the FastAPI `/api/v1` base URL if it differs from `/api/v1`.

## Available Areas

- Overview and statistics
- Users and account status
- KYC queue, document review and decisions
- Causes, translations, impact examples and utilization
- Referrals
- Append-only ledger
- Security and audit events

## KYC Access

Only a logged-in account with the `SUPER_ADMIN` role can download a securely stored KYC document or review a submission.

The dashboard downloads documents through the backend and uses an object URL for viewing. It does not receive a public Storage URL or Supabase credentials.
