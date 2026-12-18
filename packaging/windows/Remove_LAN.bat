@echo off
chcp 65001 >nul
cd /d "%~dp0"
powershell.exe -NoProfile -Command "$q=[char]34; $a='-NoProfile -ExecutionPolicy Bypass -File '+$q+(Join-Path (Get-Location) 'firewall.ps1')+$q+' -Remove'; $p=Start-Process powershell.exe -Verb RunAs -ArgumentList $a -Wait -PassThru;exit $p.ExitCode"
if errorlevel 1 (echo حذف قوانین انجام نشد.) else (echo قوانین اختصاصی حذف شدند.)
pause
