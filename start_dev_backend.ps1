Set-Location $PSScriptRoot
$env:ENV_FILE = ".env.dev"
.\.venv\Scripts\python.exe scripts\seed_dev_data.py
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
