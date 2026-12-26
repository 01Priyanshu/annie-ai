@echo off
setlocal
cd /d "%~dp0"
call "orb_runtime\Start Annie.cmd" %*
