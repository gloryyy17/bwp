# BWP Mobile (Buddhist Welfare Program — Android Flutter App)

Original Flutter Android application for the **Buddhist Welfare Program (BWP)**, integrating with Person A's FastAPI backend (`../bwp-pratham`).

## Features Implemented
- **Original BWP Branding & Themes**: Custom vector Dharmachakra-Lotus emblem (`BwpLogo`), Light ("Bodhi Parchment") & Dark ("Obsidian Vihara") Material 3 themes, English / Marathi / Hindi localization.
- **Auth, OTP & Security**: Registration, login, JWT + rotating refresh token interceptor, Android Keystore AES-256-GCM encrypted token storage (`MainActivity.kt`), 6-digit OTP verification.
- **Referrals & Private KYC**: Referral code generation/toggle/redemption (`BWP-XXXXXXXX`), private device document picker (`ACTION_OPEN_DOCUMENT`) with SHA-256 vault references, KYC review queue for `KYC_REVIEWER`/`ADMIN`.
- **Causes, Multi-Cause Split & UPI**: Category filtering, cause detail + organization profile + utilization reports, preset & custom INR amounts in integer `paise`, multi-cause split allocation, idempotent donation intents, UPI `upi://pay` deep link + server-side verification polling.
- **₹1/Day Seva, Mandates & Receipts**: ₹1/day cadence plans mapped to recurring mandates (create, pause, resume, cancel), My Giving history, QR-verifiable Digital Receipt & Certificate with native Android PDF export & sharing.

## Running & Building APK (Once Flutter SDK Is Installed)

1. Ensure Flutter SDK is on `PATH` and run:
   ```powershell
   cd bwp_mobile
   flutter pub get
   flutter analyze
   flutter test
   ```
2. Build **Debug APK** (connects to FastAPI dev server at `http://10.0.2.2:8000` by default):
   ```powershell
   flutter build apk --debug
   Copy-Item build\app\outputs\flutter-apk\app-debug.apk ..\output\bwp-debug.apk
   ```
3. Build **Release APK** (production FastAPI URL & UPI VPA, dev mock tools stripped):
   ```powershell
   flutter build apk --release --dart-define=BWP_ENV=production --dart-define=BWP_API_BASE_URL=https://api.bwp.example.org --dart-define=BWP_UPI_VPA=bwp@upi
   Copy-Item build\app\outputs\flutter-apk\app-release.apk ..\output\bwp-release.apk
   ```
