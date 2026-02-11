@echo off
echo ========================================
echo   Sahyog Auditing Telegram Bot
echo ========================================
echo.

cd /d "%~dp0"

if exist "venv\Scripts\python.exe" (
    echo Starting Telegram Bot...
    echo.
    "venv\Scripts\python.exe" start_telegram_bot.py
) else (
    echo Using system Python...
    echo.
    python telegram_bot.py
    if errorlevel 1 (
        echo.
        echo ERROR: Failed to start bot!
        echo.
        echo Please install dependencies:
        echo   py -m pip install -r requirements.txt
        echo.
        pause
    )
)

