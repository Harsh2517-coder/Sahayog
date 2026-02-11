@echo off
echo ========================================
echo   Sahayog Master Telegram Bot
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

REM Check if python-telegram-bot is installed
%PYTHON_CMD% -c "import telegram" >nul 2>&1
if errorlevel 1 (
    echo Installing dependencies...
    echo This may take a few minutes...
    echo.
    %PYTHON_CMD% -m pip install python-telegram-bot python-dotenv
    if errorlevel 1 (
        echo.
        echo ERROR: Failed to install dependencies
        echo Please install manually: %PYTHON_CMD% -m pip install python-telegram-bot python-dotenv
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

REM Run the master bot
echo Starting Master Bot...
echo.
%PYTHON_CMD% start_master_bot.py

pause

