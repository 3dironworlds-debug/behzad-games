@echo off
call "%~dp0BUILD_WINDOWS.bat" --portable-only
exit /b %errorlevel%
