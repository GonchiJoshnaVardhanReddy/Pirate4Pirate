@echo off
setlocal

cd /d "%~dp0"

where ollama >nul 2>nul
if errorlevel 1 (
  echo Ollama CLI was not found in PATH.
  echo Install Ollama first, then reopen terminal and run this file again.
  exit /b 1
)

echo Starting Ollama server on http://127.0.0.1:11434
echo Keep this terminal open while using AI endpoints.
ollama serve
