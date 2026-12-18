@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo ابتدا INSTALL.bat را اجرا کنید.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" tools\diagnose.py --full
set "result=%errorlevel%"
pause
exit /b %result%
