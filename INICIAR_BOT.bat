@echo off
chcp 65001 >nul
REM Script para iniciar el bot con correcciones automáticas

echo.
echo ════════════════════════════════════════════════════════════════════════════════
echo                    🚀 INICIANDO ARGENTUM TRADING BOT
echo ════════════════════════════════════════════════════════════════════════════════
echo.

REM Verificar que Python está instalado
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ ERROR: Python no está instalado o no está en PATH
    echo.
    echo   Instalar desde: https://www.python.org/downloads/
    pause
    exit /b 1
)

REM Ejecutar launcher que hace las correcciones automáticas
echo [OK] Python encontrado
echo.
echo 📋 Ejecutando verificación y reparación automática...
echo.

python launcher.py

if errorlevel 1 (
    echo.
    echo ❌ Error al iniciar el bot
    pause
    exit /b 1
)

pause
