# API Reference

OpenAPI documentation is available in non-production environments:

- Swagger UI: `/docs`
- ReDoc: `/redoc`
- OpenAPI JSON: `/openapi.json`

All paths below are relative to `/api/v1`.

## Authentication

| Method | Path | Authentication | Purpose |
|---|---|---|---|
| POST | `/auth/register` | None | Create a DONOR account |
| POST | `/auth/login` | None | Return access and refresh tokens |
| POST | `/auth/refresh` | Refresh token body | Rotate refresh token |
| POST | `/auth/logout` | Bearer access token | Revoke a refresh token |
| GET | `/auth/me` | Bearer access token | Read current profile |
| PATCH | `/auth/me` | Bearer access token | Update `full_name` and/or `phone` |

Registration requires `full_name`, `email` and `password`; `phone` is optional. Email and phone uniqueness are enforced.

Login returns `access_token`, `refresh_token`, `token_type` and `expires_in_seconds`.

Profile updates reject duplicate phone numbers and return `409`; invalid fields return `422`.

## KYC

| Method | Path | Authentication | Purpose |
|---|---|---|---|
| POST | `/kyc/submissions/upload` | Bearer user | Securely upload and submit a document |
| POST | `/kyc/submissions` | Bearer user | Legacy reference-only submission |
| GET | `/kyc/status` | Bearer user | Return caller's status and history |
| GET | `/kyc/queue` | SUPER_ADMIN | List submissions by status |
| GET | `/kyc/submissions/{id}` | SUPER_ADMIN | Read review details |
| GET | `/kyc/submissions/{id}/document` | SUPER_ADMIN | Download decrypted document |
| POST | `/kyc/submissions/{id}/review` | SUPER_ADMIN | Approve, reject or request correction |

Secure upload accepts PDF, JPEG or PNG signatures only. Oversized data returns `413`; invalid media returns `415`; missing storage configuration returns `503`.

Review rejection or correction requires nonblank remarks. Only `SUBMITTED` submissions can be reviewed. Approval requires secure document metadata.

## Application Submission

There is currently no dedicated application submission endpoint or application model. Do not document or integrate an invented application endpoint.
