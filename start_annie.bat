@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
  echo Run setup first: powershell -ExecutionPolicy Bypass -File .\setup_annie.ps1
  pause
  exit /b 1
)
if not exist "personal.yaml" copy /y "profiles\annie.yaml" "personal.yaml" >nul
start "Annie" ".venv\Scripts\pythonw.exe" -m sanae.app
