@echo off
rem Open Annie in its own window (starts Annie in the background if it isn't running).
cd /d "%~dp0"
start "" ".venv\Scripts\pythonw.exe" -m annie_core.app
