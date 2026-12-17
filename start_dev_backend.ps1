Set-Location $PSScriptRoot
$env:ENV_FILE = ".env.dev"

# Discover active LAN IPv4 addresses (excluding loopback, link-local, and WSL virtual subnet)
$lanIps = @(
    ipconfig |
    Select-String -Pattern "IPv4 Address.*:\s*([0-9]+\.[0-9]+\.[0-9]+\.[0-9]+)" |
    ForEach-Object { $_.Matches[0].Groups[1].Value } |
    Where-Object { $_ -notmatch "^(127\.|169\.254\.|192\.168\.224\.)" } |
    Select-Object -Unique
)

$origins = @("http://localhost:3000", "http://127.0.0.1:3000")
foreach ($ip in $lanIps) {
    $origins += "http://$ip`:8000"
    Write-Host "BWP Mobile API URL: http://$ip`:8000"
}
$env:ALLOWED_ORIGINS = ($origins -join ",")

.\.venv\Scripts\python.exe scripts\seed_dev_data.py
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
