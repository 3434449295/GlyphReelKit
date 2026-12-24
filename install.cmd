@echo off
setlocal
cd /d "%~dp0"
python -X utf8 setup_local.py %*
if errorlevel 1 (echo Install failed. & pause & exit /b 1)
echo Ready. Try: reel demo -o output\demo
if "%~1"=="" pause
