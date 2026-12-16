@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Bootstrap.ps1" -Start %*
if errorlevel 1 (echo Start failed. See error above. & pause & exit /b 1)
