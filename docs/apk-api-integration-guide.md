# Future APK API Integration Guide

Android integration has not been performed. No mobile files or APK files were inspected.

## Intended Flow

```text
Android APK
  -> POST /api/v1/auth/register
  -> POST /api/v1/auth/login
  -> GET/PATCH /api/v1/auth/me
  -> POST /api/v1/kyc/submissions/upload
  -> GET /api/v1/kyc/status
  -> FastAPI
  -> Supabase PostgreSQL
  -> Private encrypted KYC Storage
  -> React Admin
  -> SUPER_ADMIN review
  -> GET /api/v1/kyc/status
```

## Integration Rules

- Use HTTPS in deployed environments.
- Store the access token securely in Android keystore-backed storage.
- Send `Authorization: Bearer <access_token>`.
- Send only user-owned profile and KYC fields.
- Never place the Supabase secret key or encryption key in the APK.
- Never store plaintext KYC document bytes longer than required.
- Use multipart upload with `document_type`.
- Handle `401`, `403`, `409`, `413`, `415`, `422` and `503` responses.
- Respect refresh-token rotation and replay revocation.

## Existing Contract Gap

No dedicated application submission or application-status model exists in the current backend. APK work must add or separately specify this feature; it must not be represented as already available.
