param(
    [string]$ApiBaseUrl = "https://api.bwp.example.org",
    [string]$MockMode = "false",
    [switch]$SplitPerAbi
)

$ErrorActionPreference = "Stop"

if (-not (Get-Command flutter -ErrorAction SilentlyContinue)) {
    Write-Error "Flutter SDK was not found in PATH. Install Flutter 3.24+ and add flutter/bin to PATH before building the APK."
}

Push-Location (Split-Path $PSScriptRoot -Parent)
try {
    flutter pub get
    flutter analyze
    flutter test

    $argsList = @(
        "build", "apk", "--release",
        "--dart-define=BWP_API_BASE_URL=$ApiBaseUrl",
        "--dart-define=BWP_MOCK_MODE=$MockMode"
    )
    if ($SplitPerAbi) {
        $argsList += "--split-per-abi"
    }

    & flutter @argsList
    Write-Host "APK build completed. Output under build/app/outputs/flutter-apk/"
}
finally {
    Pop-Location
}
