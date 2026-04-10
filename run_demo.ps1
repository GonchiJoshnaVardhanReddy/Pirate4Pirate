$ErrorActionPreference = "Stop"

Set-Location -Path $PSScriptRoot

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env from .env.example"
}

Write-Host "Installing dependencies..."
python -m pip install -r requirements.txt --disable-pip-version-check

Write-Host "Applying migrations..."
python -m alembic upgrade head

Write-Host "Seeding demo data..."
python scripts\seed_demo_data.py

Write-Host "Starting backend on http://127.0.0.1:8000"
Write-Host "If Ollama is installed, run 'ollama serve' in another terminal."
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
