@echo off
setlocal
cd /d "%~dp0"
if /I "%~1"=="--list-devices" (
 "orb_runtime\.venv\Scripts\python.exe" -m sounddevice
 exit /b
)
call "orb_runtime\Start Annie.cmd" %*
