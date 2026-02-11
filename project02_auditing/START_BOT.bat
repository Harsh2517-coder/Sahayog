@echo off
echo ========================================
echo   Sahyog Auditing Telegram Bot
echo ========================================
echo.

cd /d "%~dp0"

echo Installing/Checking dependencies...
py -m pip install -r requirements.txt

echo.
echo Starting Telegram Bot...
echo.

py telegram_bot.py

if errorlevel 1 (
    echo.
    echo ERROR: Bot failed to start!
    echo.
    pause
)

