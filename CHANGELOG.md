# Changelog

## Unreleased

### Backend

- Added authenticated `PATCH /api/v1/auth/me` profile updates with duplicate-phone validation and audit logging.
- Preserved and documented secure encrypted KYC upload and SUPER_ADMIN review behavior.
- Added migration TLS verification using psycopg client negotiation.
- Added and retained migration and database safety checks.

### Admin Dashboard

- Documented existing real-data KYC, user, cause, referral, ledger and audit workflows.
- Verified React tests and production build.

### Documentation

- Added architecture, setup, database, Supabase, KYC, API, APK integration, testing, deployment and handover guides.
- Documented migration and backup operations as pending approval-gated work.
