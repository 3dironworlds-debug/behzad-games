@echo off
chcp 65001 >nul
cd /d "%~dp0"
start "" /wait "%~dp0BehzadGames.exe" --diagnose --full
set "rc=%errorlevel%"
if "%rc%"=="0" (echo عیب‌یابی پایان یافت.) else (echo عیب‌یابی خطا گزارش کرده است.)
if exist portable.mode (echo گزارش در پوشه data قرار دارد.) else (echo گزارش در پوشه %%LOCALAPPDATA%%\BehzadGames قرار دارد.)
pause
exit /b %rc%
