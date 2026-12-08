@echo off
rem Starts VisionGuard: backend (port 8000) and frontend (port 5173) in two windows, then opens the browser.
rem First-time setup is described in README.md (Windows quick start).

set ROOT=%~dp0

if not exist "%ROOT%backend\.venv\Scripts\python.exe" (
    echo Backend is not set up yet. See "Windows quick start" in README.md.
    pause
    exit /b 1
)
if not exist "%ROOT%frontend\node_modules" (
    echo Frontend is not set up yet. Run "npm install" in the frontend folder.
    pause
    exit /b 1
)

start "VisionGuard backend" /D "%ROOT%backend" cmd /k ".venv\Scripts\python -m uvicorn app.main:app --port 8000"
start "VisionGuard frontend" /D "%ROOT%frontend" cmd /k "npm run dev"

echo Waiting for the servers to start...
timeout /t 15 /nobreak >nul
start "" http://localhost:5173
