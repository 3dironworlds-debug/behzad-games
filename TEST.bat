@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo ابتدا فایل INSTALL.bat را اجرا کنید.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -c "import PySide6"
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m unittest discover -s tests -v
set "result=%errorlevel%"
pause
exit /b %result%
