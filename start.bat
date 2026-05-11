@echo off
REM Deepfake Detection Project - Windows Startup Script

echo.
echo ==========================================
echo Deepfake Detection Project
echo Startup Script (Windows)
echo ==========================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed. Please install Python 3.8+
    pause
    exit /b 1
)

REM Check Node
node --version >nul 2>&1
if errorlevel 1 (
    echo Error: Node.js is not installed. Please install Node.js 16+
    pause
    exit /b 1
)

echo Python version:
python --version
echo.
echo Node version:
node --version
echo.

REM Backend setup
echo Setting up Backend...
cd backend

if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

echo Activating virtual environment...
call venv\Scripts\activate.bat

echo Installing dependencies...
pip install -q -r requirements.txt

echo Starting FastAPI server...
start cmd /k "python -m uvicorn app.main:app --reload"

echo.
echo Setting up Frontend...
cd ..\frontend

echo Installing dependencies...
call npm install -q

echo Starting React development server...
start cmd /k "npm run dev"

echo.
echo ==========================================
echo Both servers are starting!
echo ==========================================
echo.
echo Backend:  http://localhost:8000
echo Frontend: http://localhost:3000
echo API Docs: http://localhost:8000/docs
echo.
pause
