@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Run setup first: powershell -ExecutionPolicy Bypass -File .\setup_annie.ps1
  exit /b 1
)
if not exist "personal.yaml" copy /y "profiles\annie.yaml" "personal.yaml" >nul
".venv\Scripts\python.exe" -m annie %*
