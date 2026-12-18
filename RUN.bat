@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo ابتدا فایل INSTALL.bat را اجرا کنید.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" main.py
if errorlevel 1 (
  echo اجرای برنامه ناموفق بود.
  pause
  exit /b 1
)
