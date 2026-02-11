@echo off
echo ========================================
echo   Sahyog Marketplace Telegram Bot
echo ========================================
echo.

REM Change to script directory
cd /d "%~dp0"

REM Check if virtual environment exists
if exist "venv\Scripts\python.exe" (
    echo Using virtual environment Python...
    echo.
    
    REM Check if dependencies are installed
    venv\Scripts\python.exe -c "import telegram" >nul 2>&1
    if errorlevel 1 (
        echo Installing dependencies...
        venv\Scripts\python.exe -m pip install -r requirements.txt
        if errorlevel 1 (
            echo.
            echo ERROR: Failed to install dependencies
            pause
            exit /b 1
        )
        echo Dependencies installed successfully!
        echo.
    ) else (
        echo Dependencies already installed.
        echo.
    )
    
    echo Starting Telegram Bot...
    echo.
    venv\Scripts\python.exe start_telegram_bot.py
) else (
    echo Virtual environment not found. Creating one...
    echo.
    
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
    
    echo Creating virtual environment...
    %PYTHON_CMD% -m venv venv
    if errorlevel 1 (
        echo ERROR: Failed to create virtual environment
        pause
        exit /b 1
    )
    
    echo Installing dependencies...
    venv\Scripts\python.exe -m pip install --upgrade pip
    venv\Scripts\python.exe -m pip install -r requirements.txt
    if errorlevel 1 (
        echo.
        echo ERROR: Failed to install dependencies
        pause
        exit /b 1
    )
    
    echo.
    echo Virtual environment created and dependencies installed!
    echo.
    echo Starting Telegram Bot...
    echo.
    venv\Scripts\python.exe start_telegram_bot.py
)

pause

