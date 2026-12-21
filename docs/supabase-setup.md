# Supabase Setup

Configure the FastAPI environment with private values only:

```text
DATABASE_URL=<PostgreSQL Session Pooler URL>
SUPABASE_URL=<HTTPS Supabase project URL>
SUPABASE_SECRET_KEY=<sb_secret_... API key>
KYC_ENCRYPTION_KEY=<base64-encoded 32-byte key>
```

Do not place credentials in source files or browser configuration.

`DATABASE_URL` must use SSL. The migration script validates TLS and the expected project reference.

`SUPABASE_SECRET_KEY` is sent in the Supabase `apikey` header only. The legacy `service_role` JWT is not used.

The private bucket is `kyc-documents`. It must remain non-public and allow encrypted object upload. Loss of `KYC_ENCRYPTION_KEY` makes stored KYC documents unrecoverable.
