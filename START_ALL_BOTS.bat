@echo off
title Start All Telegram Bots
color 0A
echo ========================================
echo   STARTING ALL TELEGRAM BOTS
echo ========================================
echo.
echo This will start 5 Telegram bots + 3 servers in separate windows:
echo   1. 🚀 MASTER BOT (Central Hub)
echo   2. Route Optimization Django Server (port 8001)
echo   3. Route Optimization Bot (project01)
echo   4. Marketplace Django Server (port 8000)
echo   5. Sahyog Marketplace Bot
echo   6. Financial Ledger Bot (project04)
echo   7. Auditing Flask Server (port 5000)
echo   8. Waste Auditing Bot (project02)
echo.
echo ========================================
echo.

REM Get the directory where this batch file is located
set "MASTER_DIR=%~dp0"

REM Start Master Bot (First - Central Hub)
echo [1/8] Starting Master Bot (Central Hub)...
start "Sahayog Master Bot" /D "%MASTER_DIR%" cmd /k "START_MASTER_BOT.bat"
timeout /t 2 /nobreak >nul

REM Start Django Server for Route Optimization (Project 01)
echo [2/8] Starting Route Optimization Django Server...
start "Route Optimization Django Server" /D "%MASTER_DIR%project01_route_opt" cmd /k "START_SERVER.bat"
timeout /t 3 /nobreak >nul

REM Start Route Optimization Bot (Project 01)
echo [3/8] Starting Route Optimization Bot...
start "Route Optimization Bot" /D "%MASTER_DIR%project01_route_opt" cmd /k "START_TELEGRAM_BOT.bat"
timeout /t 2 /nobreak >nul

REM Start Django Server for Marketplace (required for marketplace bot)
echo [4/8] Starting Marketplace Django Server...
start "Marketplace Django Server" /D "%MASTER_DIR%sahayog_marketplace" cmd /k "START_SERVER.bat"
timeout /t 3 /nobreak >nul

REM Start Sahyog Marketplace Bot
echo [5/8] Starting Sahyog Marketplace Bot...
start "Sahyog Marketplace Bot" /D "%MASTER_DIR%sahayog_marketplace" cmd /k "START_TELEGRAM_BOT.bat"
timeout /t 2 /nobreak >nul

REM Start Financial Ledger Bot (Project 04)
echo [6/8] Starting Financial Ledger Bot...
start "Financial Ledger Bot" /D "%MASTER_DIR%project04" cmd /k "START_TELEGRAM_BOT.bat"
timeout /t 2 /nobreak >nul

REM Start Flask Server for Auditing Bot (Project 02)
echo [7/8] Starting Flask Server for Auditing Bot...
start "Auditing Flask Server" /D "%MASTER_DIR%project02_auditing" cmd /k "python app.py"
timeout /t 3 /nobreak >nul

REM Start Auditing Telegram Bot (Project 02)
echo [8/8] Starting Auditing Telegram Bot...
start "Waste Auditing Bot" /D "%MASTER_DIR%project02_auditing" cmd /k "START_TELEGRAM_BOT.bat"
timeout /t 2 /nobreak >nul

echo.
echo ========================================
echo   ALL BOTS STARTED!
echo ========================================
echo.
echo Eight separate windows have been opened:
echo   - 🚀 Sahayog Master Bot (Central Hub)
echo   - Route Optimization Django Server (http://localhost:8001)
echo   - Route Optimization Bot
echo   - Marketplace Django Server (http://localhost:8000)
echo   - Sahyog Marketplace Bot
echo   - Financial Ledger Bot
echo   - Auditing Flask Server (http://localhost:5000)
echo   - Waste Auditing Bot
echo.
echo Each bot is running in its own window.
echo Close individual windows to stop specific bots.
echo.
echo 💡 <b>MASTER BOT:</b> Use /start to access all services!
echo.
echo NOTE: 
echo   - Master Bot provides access to all 4 bots
echo   - Route Optimization Bot uses Django ORM (server optional but recommended)
echo   - Marketplace Bot requires Django Server (port 8000)
echo   - Auditing Bot requires Flask Server (port 5000)
echo   All servers have been started automatically.
echo.
echo To stop all bots, run: KILL_ALL_BOTS.bat
echo.
echo Press any key to exit this window...
pause >nul

