@echo off
REM Batch script to run automated test

cls

echo.
echo ================================================================================
echo [TEST AUTOMATIZADO] PRUEBA DE 5+ SENALES CON TELEGRAM
echo ================================================================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python no encontrado. Instala Python primero.
    pause
    exit /b 1
)

echo [OK] Python encontrado
echo.

REM Run test
echo [*] Iniciando prueba automatizada...
echo.

python TEST_TELEGRAM_INTEGRATION.py

echo.
echo ================================================================================
echo [OK] Prueba finalizada
echo ================================================================================
echo.
pause
