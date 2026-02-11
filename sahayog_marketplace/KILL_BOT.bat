@echo off
echo ========================================
echo   Kill All Bot Instances
echo ========================================
echo.

echo Stopping all Python processes related to telegram bot...
Get-Process python -ErrorAction SilentlyContinue | Where-Object {$_.CommandLine -like "*telegram_bot*" -or $_.CommandLine -like "*start_telegram_bot*"} | Stop-Process -Force -ErrorAction SilentlyContinue

echo.
echo ✅ All bot instances stopped!
echo.
pause

