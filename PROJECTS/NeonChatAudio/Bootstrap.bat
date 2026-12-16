@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Bootstrap.ps1" %*
set "RC=%ERRORLEVEL%"
if not "%~1"=="" exit /b %RC%
if not "%RC%"=="0" echo Setup failed. See error above.
pause
exit /b %RC%
