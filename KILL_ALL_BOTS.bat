@echo off
echo ========================================
echo   STOPPING ALL TELEGRAM BOTS
echo ========================================
echo.
echo This will close all Telegram bot windows...
echo.

REM Kill Master Bot
taskkill /FI "WINDOWTITLE eq Sahayog Master Bot*" /T /F >nul 2>&1

REM Kill Route Optimization Django Server
taskkill /FI "WINDOWTITLE eq Route Optimization Django Server*" /T /F >nul 2>&1

REM Kill Route Optimization Bot
taskkill /FI "WINDOWTITLE eq Route Optimization Bot*" /T /F >nul 2>&1

REM Kill Marketplace Django Server
taskkill /FI "WINDOWTITLE eq Marketplace Django Server*" /T /F >nul 2>&1
taskkill /FI "WINDOWTITLE eq Django Server*" /T /F >nul 2>&1

REM Kill Sahyog Marketplace Bot
taskkill /FI "WINDOWTITLE eq Sahyog Marketplace Bot*" /T /F >nul 2>&1

REM Kill Financial Ledger Bot
taskkill /FI "WINDOWTITLE eq Financial Ledger Bot*" /T /F >nul 2>&1

REM Kill Auditing Flask Server
taskkill /FI "WINDOWTITLE eq Auditing Flask Server*" /T /F >nul 2>&1

REM Kill Waste Auditing Bot
taskkill /FI "WINDOWTITLE eq Waste Auditing Bot*" /T /F >nul 2>&1

REM Also kill any Python processes running telegram bots (fallback)
taskkill /FI "IMAGENAME eq python.exe" /FI "WINDOWTITLE eq *Bot*" /T /F >nul 2>&1
taskkill /FI "IMAGENAME eq python.exe" /FI "WINDOWTITLE eq *Flask*" /T /F >nul 2>&1

echo All Telegram bots and Flask server have been stopped.
echo.
pause

