@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0" || exit /b 1
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%\backend"
set "PY=%CD%\.venv\Scripts\python.exe"
if not exist "%PY%" (
  py -3 -c "import sys; assert sys.version_info >= (3,11)" >nul 2>nul
  if errorlevel 1 (
    python -c "import sys; assert sys.version_info >= (3,11)" >nul 2>nul
    if errorlevel 1 goto missing
    python -m venv .venv || goto failed
  ) else (
    py -3 -m venv .venv || goto failed
  )
)
"%PY%" -c "import sys; assert sys.version_info >= (3,11)" || goto missing
"%PY%" -c "from zoneinfo import ZoneInfo; ZoneInfo('America/New_York')" 2>nul
if errorlevel 1 (
  "%PY%" -m pip install --disable-pip-version-check tzdata || goto failed
)
if /i "%~1"=="--smoke" (
  set "QUANTH_MODE=demo"
  set "QUANTH_DB=data/local/windows-smoke.db"
  "%PY%" -m quanth --once || exit /b 1
  exit /b 0
)
if /i "%~1"=="--worker" goto worker
if /i "%~1"=="--demo" goto demo
echo.
echo    QUANTH   /   Windows paper lab
echo.
echo    1   Activate market data and Telegram
echo    2   Open saved paper dashboard
echo    3   Explore synthetic demo
echo    4   Check private settings
echo    5   Remove sign-in startup
echo    6   Exit
choice /c 123456 /n /m "Select 1-6: "
if errorlevel 6 exit /b 0
if errorlevel 5 goto remove
if errorlevel 4 goto status
if errorlevel 3 goto demo
if errorlevel 2 goto worker
"%PY%" -m quanth.activate
goto done
:worker
"%PY%" -m quanth.activate --worker
goto done
:demo
set "QUANTH_MODE=demo"
"%PY%" -m quanth --open
goto done
:status
"%PY%" -m quanth.activate --status
goto done
:remove
"%PY%" -m quanth.activate --uninstall
goto done
:missing
echo Please install Python 3.11 or newer from python.org and relaunch.
:failed
echo Setup failed. Check internet access and write permissions.
pause
exit /b 1
:done
pause
