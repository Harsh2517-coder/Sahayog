@echo off
echo ========================================
echo   SAHAYOG AI MARKETPLACE SERVER
echo ========================================
echo.

REM Change to script directory
cd /d "%~dp0"

if exist "venv\Scripts\python.exe" (
    echo Using virtual environment Python...
    echo.
    echo Starting Django server...
    echo Marketplace will be available at: http://127.0.0.1:8000
    echo.
    echo Press Ctrl+C to stop the server
    echo.
    venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
) else (
    echo Virtual environment not found. Using system Python...
    python --version >nul 2>&1
    if errorlevel 1 (
       echo ERROR: Python not found.
       pause
       exit /b 1
    )
    python manage.py runserver 127.0.0.1:8000
)

pause
