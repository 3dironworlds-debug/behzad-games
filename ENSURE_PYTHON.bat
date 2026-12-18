@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0"
set "TARGET=%~1"
if not "%TARGET%"==".venv" if not "%TARGET%"==".buildvenv" exit /b 2
rem Validate existing environment before using it.
if not exist "%TARGET%\Scripts\python.exe" goto find_python
"%TARGET%\Scripts\python.exe" -I -c "import sys,struct,venv; assert (3,10)<=sys.version_info[:2]<=(3,13) and struct.calcsize('P')==8 and sys.platform=='win32' and sys.prefix!=sys.base_prefix" >nul 2>&1
if not errorlevel 1 goto ensure_pip
:find_python
if defined BEHZAD_PYTHON (
    call :probe "%BEHZAD_PYTHON%"
    if not errorlevel 1 goto selected
    echo مسیر BEHZAD_PYTHON معتبر نیست؛ جستجوی خودکار ادامه دارد.
)
call :probe py -3.12-64
if not errorlevel 1 goto selected
call :probe py -3.11-64
if not errorlevel 1 goto selected
call :probe py -3.13-64
if not errorlevel 1 goto selected
call :probe py -3.10-64
if not errorlevel 1 goto selected
call :probe py -3.12
if not errorlevel 1 goto selected
call :probe py -3.11
if not errorlevel 1 goto selected
call :probe py -3.13
if not errorlevel 1 goto selected
call :probe py -3.10
if not errorlevel 1 goto selected
call :probe python
if not errorlevel 1 goto selected
call :probe python3
if not errorlevel 1 goto selected
for %%V in (312 311 313 310) do (
    if exist "%LocalAppData%\Programs\Python\Python%%V\python.exe" (
        call :probe "%LocalAppData%\Programs\Python\Python%%V\python.exe"
        if not errorlevel 1 goto selected
    )
    if exist "%ProgramFiles%\Python%%V\python.exe" (
        call :probe "%ProgramFiles%\Python%%V\python.exe"
        if not errorlevel 1 goto selected
    )
    if exist "C:\Python%%V\python.exe" (
        call :probe "C:\Python%%V\python.exe"
        if not errorlevel 1 goto selected
    )
)
echo پایتون سالم ۶۴ بیتی نسخه ۳.۱۰ تا ۳.۱۳ یافت نشد.
echo نسخه ۳.۱۲ یا ۳.۱۱ را نصب کنید یا مسیر BEHZAD_PYTHON را تعیین کنید.
echo https://www.python.org/downloads/windows/
exit /b 10
:selected
echo Python: %PY_CMD%
%PY_CMD% -I -c "import sys; print(sys.executable); print(sys.version)"
if not exist "%TARGET%" goto create_env
:backup_name
set "BACKUP=%TARGET%.backup-%RANDOM%-%RANDOM%"
if exist "%BACKUP%" goto backup_name
ren "%TARGET%" "%BACKUP%"
if errorlevel 1 (
    echo انتقال محیط مجازی قبلی ناموفق بود. برنامه‌های باز را ببندید.
    exit /b 11
)
echo محیط قبلی بدون حذف اطلاعات منتقل شد: %BACKUP%
:create_env
%PY_CMD% -I -m venv "%TARGET%"
if errorlevel 1 exit /b 12
:ensure_pip
"%TARGET%\Scripts\python.exe" -I -m pip --version >nul 2>&1
if not errorlevel 1 exit /b 0
"%TARGET%\Scripts\python.exe" -I -m ensurepip --upgrade
if errorlevel 1 exit /b 13
exit /b 0
:probe
rem Only accept a real interpreter which can import venv and ensurepip.
%* -I -c "import sys,struct,venv,ensurepip; assert sys.platform=='win32' and (3,10)<=sys.version_info[:2]<=(3,13) and struct.calcsize('P')==8" >nul 2>&1
if errorlevel 1 exit /b 1
set "PY_CMD=%*"
exit /b 0
