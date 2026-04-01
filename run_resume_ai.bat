@echo off
setlocal
cd /d "%~dp0"

echo ==========================================
echo    Starting Resume AI - Please wait...
echo ==========================================

:: Start FastAPI backend in a separate minimized window
echo [1/2] Starting Backend API...
start "Resume AI Backend" /min python -m uvicorn app.main:app --port 8000

:: Wait a few seconds for the backend to initialize
timeout /t 5 /nobreak > nul

:: Start Streamlit frontend
echo [2/2] Starting Frontend UI...
echo The app will open in your browser shortly.
python -m streamlit run frontend/streamlit_app.py

echo.
echo ==========================================
echo    Resume AI is now running.
echo    Close this window to stop the UI.
echo    Use 'stop_resume_ai.bat' to fully stop.
echo ==========================================
pause
