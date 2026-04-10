@echo off
setlocal

cd /d "%~dp0"

if not exist ".env" (
  copy ".env.example" ".env" >nul
  echo Created .env from .env.example
)

echo Installing dependencies...
python -m pip install -r requirements.txt --disable-pip-version-check
if errorlevel 1 goto :error

echo Applying migrations...
python -m alembic upgrade head
if errorlevel 1 goto :error

echo Seeding demo data...
python scripts\seed_demo_data.py
if errorlevel 1 goto :error

echo Starting backend on http://127.0.0.1:8000
echo If Ollama is installed, run "ollama serve" in another terminal.
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
if errorlevel 1 goto :error

goto :eof

:error
echo Demo setup failed.
exit /b 1
