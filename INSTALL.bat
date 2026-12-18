@echo off
chcp 65001 >nul
setlocal DisableDelayedExpansion
cd /d "%~dp0"
call "%~dp0ENSURE_PYTHON.bat" .venv
if errorlevel 1 goto failed_python
".venv\Scripts\python.exe" -I -m pip install -r requirements.txt
if errorlevel 1 goto failed_pip
".venv\Scripts\python.exe" -I -c "from PySide6.QtWidgets import QApplication; from PySide6.QtSvg import QSvgRenderer; from PySide6.QtMultimedia import QMediaPlayer,QAudioOutput,QSoundEffect; import psutil; print('Qt dependencies OK')"
if errorlevel 1 goto failed_qt
echo نصب با موفقیت انجام شد.
if not defined CI pause
exit /b 0
:failed_python
echo ساخت محیط مجازی ناموفق بود. پیام تشخیص پایتون را بررسی کنید.
goto failed
:failed_pip
echo نصب وابستگی‌ها ناموفق بود. اتصال اینترنت و خطای pip را بررسی کنید.
goto failed
:failed_qt
echo بارگذاری وابستگی‌های گرافیکی یا صوتی ناموفق بود. خطای بالا را بررسی کنید.
:failed
if not defined CI pause
exit /b 1
