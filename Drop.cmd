@echo off
setlocal
chcp 65001 >nul
"%~dp0.venv\Scripts\python.exe" -X utf8 "%~dp0reel_cli.py" drop "%~1" "%~2" "%~3"
pause
