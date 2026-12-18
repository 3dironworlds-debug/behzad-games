@echo off
chcp 65001 >nul
setlocal DisableDelayedExpansion
cd /d "%~dp0"
call "%~dp0ENSURE_PYTHON.bat" .buildvenv
if errorlevel 1 goto failed
".buildvenv\Scripts\python.exe" -I -m pip install -r requirements-build.txt
if errorlevel 1 goto failed
".buildvenv\Scripts\python.exe" tools\build_windows.py %*
if errorlevel 1 goto failed
echo خروجی ساخت در پوشه release قرار دارد.
if not defined CI pause
exit /b 0
:failed
echo ساخت ناموفق بود. پیام بالا را بررسی کنید.
if not defined CI pause
exit /b 1
