@echo off
REM Restart bot with improved PUT button selector fix
REM This script applies the latest selector improvements and restarts the bot

echo.
echo ===================================================
echo RESTARTING BOT WITH IMPROVED PUT BUTTON SELECTORS
echo ===================================================
echo.
echo Changes applied:
echo - Enhanced PUT/CALL selectors (40+ variations)
echo - Better error handling and logging
echo - Fallback XPath text search method
echo - Improved element detection before clicking
echo.

REM Kill any existing bot processes
taskkill /F /IM python.exe >nul 2>&1

REM Wait a moment
timeout /t 2 /nobreak

REM Start the bot with the improved trade executor
echo Starting bot...
python main.py

pause
