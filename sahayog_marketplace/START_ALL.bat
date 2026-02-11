@echo off
echo ========================================
echo   SAHAYOG MARKETPLACE - START ALL
echo ========================================
echo.
echo This will start:
echo 1. Django Server (port 8000)
echo 2. Telegram Bot
echo.
echo Press Ctrl+C in each window to stop
echo.

if not exist "venv\Scripts\python.exe" (
    echo ERROR: Virtual environment not found!
    echo Please create it first: python -m venv venv
    pause
    exit /b 1
)

echo Starting Django Server...
start "Django Server" venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000

timeout /t 3 /nobreak >nul

echo Starting Telegram Bot...
start "Telegram Bot" venv\Scripts\python.exe start_telegram_bot.py

echo.
echo ✅ Both servers started!
echo.
echo Django Server: http://127.0.0.1:8000
echo Telegram Bot: Check the bot window for status
echo.
pause

