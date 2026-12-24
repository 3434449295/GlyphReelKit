@echo off
setlocal
chcp 65001 >nul
if not exist "%~dp0.venv\Scripts\python.exe" (echo Run install.cmd first. & exit /b 1)
"%~dp0.venv\Scripts\python.exe" -X utf8 "%~dp0reel_cli.py" %*
