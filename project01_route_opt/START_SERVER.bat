@echo off
echo ========================================
echo   Route Optimization Django Server
echo ========================================
echo.

REM Change to script directory
cd /d "%~dp0"

REM Check if Python is available (prefer 'python' command for stable version)
python --version >nul 2>&1
if errorlevel 1 (
    py --version >nul 2>&1
    if errorlevel 1 (
        echo ERROR: Python is not installed or not in PATH
        pause
        exit /b 1
    )
    set PYTHON_CMD=py
) else (
    set PYTHON_CMD=python
)

echo Checking dependencies...
echo.

REM Check if Django is installed
%PYTHON_CMD% -c "import django" >nul 2>&1
if errorlevel 1 (
    echo Installing dependencies from requirements.txt...
    echo This may take a few minutes...
    echo.
    %PYTHON_CMD% -m pip install -r requirements.txt
    if errorlevel 1 (
        echo.
        echo ERROR: Failed to install dependencies
        echo Please install manually: %PYTHON_CMD% -m pip install -r requirements.txt
        pause
        exit /b 1
    )
    echo.
    echo Dependencies installed successfully!
    echo.
) else (
    echo Dependencies already installed.
    echo.
)

REM Run migrations
echo Running database migrations...
%PYTHON_CMD% manage.py migrate --noinput >nul 2>&1

REM Start Django server
echo.
echo Starting Django server...
echo Server will be available at: http://127.0.0.1:8001
echo.
echo Press Ctrl+C to stop the server
echo.
%PYTHON_CMD% manage.py runserver 127.0.0.1:8001

pause

