@echo off
cd /d "%~dp0"

echo ==========================================
echo    Stopping Resume AI...
echo ==========================================

:: Kill all python processes
:: Note: This will stop ALL running Python scripts on this machine.
taskkill /f /im python.exe > nul 2>&1

echo.
echo All Resume AI processes have been stopped.
echo You can now safely close this window.
echo ==========================================
timeout /t 3
