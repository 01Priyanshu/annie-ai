@echo off
rem Desktop overlay for Annie: start/stop, push-to-talk, chats, memories, due today.
cd /d "%~dp0"
start "" ".venv\Scripts\pythonw.exe" -m annie_core.overlay
