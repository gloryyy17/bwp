# APK API Integration Guide (Phase 9 Audit & Alignment)

Inspected Android/Flutter client (`bwp_mobile/`) against the FastAPI backend (`app/api/v1/`). Flutter SDK is not installed locally, so APK binary rebuild was not run on this machine.

## Verified Compatible Endpoints

| Mobile Client Method (`live_bwp_repository.dart`) | Backend Endpoint | Status |
|---|---|---|
| `checkBackendHealth` | `GET /health` | Compatible |
| `register` (with optional `referral_code`) | `POST /api/v1/auth/register` | Compatible (updated in Phase 2/9) |
| `login` / `logout` / `refresh` / `getMe` | `POST /api/v1/auth/*`, `GET /api/v1/auth/me` | Compatible |
| `requestOtp` / `verifyOtp` | `POST /api/v1/auth/otp/request`, `/verify` | Compatible |
| `generateReferralCode` / `listMyReferralCodes` / `toggleReferralCode` / `redeemReferralCode` | `/api/v1/referrals/*` | Compatible |
| `submitKycDocument` (raw bytes + `Content-Type`) | `POST /api/v1/kyc/submissions/upload?document_type=...` | Compatible (encrypted upload) |
| `getKycOverview` | `GET /api/v1/kyc/status` | Compatible |
| `getTransparencySummary` | `GET /api/v1/transparency/summary` | Compatible (added in Phase 2) |
| `listCauses` / `getCauseDetail` / `submitUtilizationReport` | `/api/v1/causes/*` | Compatible |
| `createDonationIntent` / `listDonationIntents` / `getDonationIntentDetail` | `/api/v1/donations/intents*` | Compatible |
| `createPaymentAttempt` / `simulateDevWebhookVerification` / `createMandate` / `listMandates` / `updateMandateStatus` | `/api/v1/payments/*` | Compatible |

## Remaining APK Contract Gaps & Release Requirements

1. **`POST /api/v1/auth/google` (Not Implemented on Backend)**:
   - `LiveBwpRepository.signInWithGoogle` calls `POST /api/v1/auth/google`, which does not exist in the FastAPI backend (and Google OAuth server verification is not configured). `LiveBwpRepository` now maps `404` on `/auth/google` to an explicit `GOOGLE_AUTH_UNAVAILABLE` message directing users to email/password + referral registration until Google ID-token validation (`google-auth`) is implemented.
2. **Base URL Normalization (`api_client.dart` & `app_config.dart`)**:
   - `BwpApiClient` now normalizes trailing `/` and `/api/v1` suffixes cleanly for runtime URL edits, while production builds (`kReleaseMode` or `BWP_ENV=production`) require `--dart-define=BWP_API_BASE_URL=https://<deployed-backend>.onrender.com` (HTTPS origin only; no trailing slash or path).
   - `LiveBwpRepository.register` omits blank optional `phone` / `referral_code` fields cleanly.
   - Never place `SUPABASE_SECRET_KEY` or `KYC_ENCRYPTION_KEY` in the mobile app.
3. **No Dedicated Application Model**:
   - User onboarding uses registration + referral redemption + KYC submission (`/kyc/submissions/upload` & `/kyc/status`); no separate application entity exists.
