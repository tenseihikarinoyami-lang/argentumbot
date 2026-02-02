# Ejecuta la prueba de forma simple en PowerShell

Clear-Host

Write-Host ""
Write-Host "████████████████████████████████████████████████████████████████████████████████████████████████" -ForegroundColor Cyan
Write-Host "██" -ForegroundColor Cyan -NoNewline; Write-Host " PRUEBA AUTOMATICA: 5+ SENALES CON TELEGRAM NOTIFICATIONS" -ForegroundColor White -NoNewline; Write-Host " ██" -ForegroundColor Cyan
Write-Host "████████████████████████████████████████████████████████████████████████████████████████████████" -ForegroundColor Cyan
Write-Host ""

# Verificar Python
Write-Host "[*] Verificando que Python está instalado..." -ForegroundColor Yellow
$pythonVersion = python --version 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "[ERROR] Python no está instalado" -ForegroundColor Red
    Write-Host ""
    Read-Host "Presiona ENTER para salir"
    exit
}

Write-Host "[OK] Python: $pythonVersion" -ForegroundColor Green
Write-Host ""

# Verificar archivos necesarios
Write-Host "[*] Verificando archivos necesarios..." -ForegroundColor Yellow
$filesOk = $true

if (Test-Path "config.json") {
    Write-Host "[OK] config.json encontrado" -ForegroundColor Green
} else {
    Write-Host "[ERROR] config.json no encontrado" -ForegroundColor Red
    $filesOk = $false
}

if (Test-Path "main.py") {
    Write-Host "[OK] main.py encontrado" -ForegroundColor Green
} else {
    Write-Host "[ERROR] main.py no encontrado" -ForegroundColor Red
    $filesOk = $false
}

if (Test-Path "notifications.py") {
    Write-Host "[OK] notifications.py encontrado" -ForegroundColor Green
} else {
    Write-Host "[ERROR] notifications.py no encontrado" -ForegroundColor Red
    $filesOk = $false
}

if ($filesOk -eq $false) {
    Write-Host ""
    Write-Host "[ERROR] Faltan archivos necesarios" -ForegroundColor Red
    Read-Host "Presiona ENTER para salir"
    exit
}

Write-Host ""
Write-Host "████████████████████████████████████████████████████████████████████████████████████████████████" -ForegroundColor Cyan
Write-Host "██" -ForegroundColor Cyan -NoNewline; Write-Host " INICIANDO PRUEBA" -ForegroundColor White -NoNewline; Write-Host " ██" -ForegroundColor Cyan
Write-Host "████████████████████████████████████████████████████████████████████████████████████████████████" -ForegroundColor Cyan
Write-Host ""

Write-Host "Duracion estimada: 5-10 minutos" -ForegroundColor Cyan
Write-Host ""
Write-Host "La prueba hará:" -ForegroundColor Cyan
Write-Host "  1. Verificará requisitos" -ForegroundColor Cyan
Write-Host "  2. Iniciará bot en background" -ForegroundColor Cyan
Write-Host "  3. Esperará 5+ señales" -ForegroundColor Cyan
Write-Host "  4. Verificará notificaciones a Telegram" -ForegroundColor Cyan
Write-Host "  5. Mostrará reporte final" -ForegroundColor Cyan
Write-Host ""
Write-Host "Presiona ENTER para comenzar..." -ForegroundColor Yellow
Read-Host ""

Write-Host ""
Write-Host "████████████████████████████████████████████████████████████████████████████████████████████████" -ForegroundColor Cyan
Write-Host "[*] Ejecutando prueba..." -ForegroundColor Yellow
Write-Host "████████████████████████████████████████████████████████████████████████████████████████████████" -ForegroundColor Cyan
Write-Host ""

# Ejecutar prueba
python TEST_TELEGRAM_INTEGRATION.py

# Resumen final
Write-Host ""
Write-Host "████████████████████████████████████████████████████████████████████████████████████████████████" -ForegroundColor Cyan
Write-Host "██" -ForegroundColor Cyan -NoNewline; Write-Host " PRUEBA COMPLETADA" -ForegroundColor White -NoNewline; Write-Host " ██" -ForegroundColor Cyan
Write-Host "████████████████████████████████████████████████████████████████████████████████████████████████" -ForegroundColor Cyan
Write-Host ""

Write-Host "Verifica lo siguiente:" -ForegroundColor Yellow
Write-Host "  1. Abre Telegram y busca notificaciones del bot" -ForegroundColor Yellow
Write-Host "  2. Accede a: http://localhost:5000/history" -ForegroundColor Yellow
Write-Host "  3. Revisa la tabla de operaciones" -ForegroundColor Yellow
Write-Host "  4. Intenta descargar el CSV" -ForegroundColor Yellow
Write-Host ""

Write-Host "Documentación:" -ForegroundColor Cyan
Write-Host "  - PRUEBA_CHECKLIST.md" -ForegroundColor Cyan
Write-Host "  - EJECUTAR_PRUEBA_5_SENALES.txt" -ForegroundColor Cyan
Write-Host "  - TELEGRAM_HISTORY_FIX_NOW.txt" -ForegroundColor Cyan
Write-Host ""

Write-Host "Presiona ENTER para salir..." -ForegroundColor Yellow
Read-Host ""
