@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo این ابزار فقط در شبکه خصوصی و برای برنامه بهزاد اجازه ورود ایجاد می‌کند.
pause
powershell.exe -NoProfile -Command "$q=[char]34; $a='-NoProfile -ExecutionPolicy Bypass -File '+$q+(Join-Path (Get-Location) 'firewall.ps1')+$q+''; $p=Start-Process powershell.exe -Verb RunAs -ArgumentList $a -Wait -PassThru;exit $p.ExitCode"
if errorlevel 1 (echo تنظیم فایروال انجام نشد.) else (echo تنظیم فایروال انجام شد.)
pause
