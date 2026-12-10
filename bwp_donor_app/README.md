# BWP Donor Android App (`bwp_donor_app`)

Flutter Android donor application for the **Buddhist Welfare Program (BWP)** covering:
- **M8**: Donor onboarding (register, login, OTP verification, referral code, KYC), welfare causes, campaign details, secure UPI donation verification & receipts, and My Giving dashboard with monthly chart
- **M6**: Public transparency dashboard (collected, utilized, remaining funds), About BWP & published fund utilization reports
- **M9**: ₹1 a Day collective banner, live member counter & recurring donation mandate setup/management
- **M10**: Marathi (`mr`), Hindi (`hi`), and English (`en`) localization, automated unit/widget tests, ProGuard & Android APK release build

## Backend Integration

Integrates with Person A's FastAPI backend in `../bwp-pratham`.
Configure the API base URL and mock contract mode at build/run time:

```bash
flutter run --dart-define=BWP_API_BASE_URL=http://10.0.2.2:8000 --dart-define=BWP_MOCK_MODE=true
```

> Note: `10.0.2.2` maps to host `127.0.0.1` from the Android Emulator. For physical devices, pass your LAN IP or HTTPS domain.

## Testing & Verification

```bash
flutter pub get
flutter analyze
flutter test
```

## Release Signing & APK Generation

1. (Optional for production Play Store / release signing) Copy `android/key.properties.example` to `android/key.properties` and configure your `.jks` keystore. Without `android/key.properties`, Gradle falls back to debug signing for QA APK builds.
2. Build the release APK:

```powershell
.\scripts\build_apk.ps1 -ApiBaseUrl "https://api.bwp.example.org" -MockMode "false"
```

Or run directly:

```bash
flutter build apk --release --dart-define=BWP_API_BASE_URL=https://api.bwp.example.org --dart-define=BWP_MOCK_MODE=false
```
