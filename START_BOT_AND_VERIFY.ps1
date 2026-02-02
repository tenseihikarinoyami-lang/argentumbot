# PowerShell script to start bot and verify Telegram + History integration

Write-Host ""
Write-Host "================================================================================================" -ForegroundColor Cyan
Write-Host "[PHASE 5] INICIANDO BOT CON VERIFICACION DE TELEGRAM + HISTORICO" -ForegroundColor Cyan
Write-Host "================================================================================================" -ForegroundColor Cyan
Write-Host ""

# Check if Python is installed
Write-Host "[*] Verificando Python..." -ForegroundColor Yellow
python --version
if ($LASTEXITCODE -ne 0) {
    Write-Host "[ERROR] Python no encontrado. Instala Python primero." -ForegroundColor Red
    exit
}

Write-Host "[OK] Python disponible" -ForegroundColor Green
Write-Host ""

# Check if config.json exists
Write-Host "[*] Verificando config.json..." -ForegroundColor Yellow
if (-Not (Test-Path "config.json")) {
    Write-Host "[ERROR] config.json no encontrado" -ForegroundColor Red
    exit
}
Write-Host "[OK] config.json encontrado" -ForegroundColor Green

# Check if notifications.py exists
Write-Host "[*] Verificando notifications.py..." -ForegroundColor Yellow
if (-Not (Test-Path "notifications.py")) {
    Write-Host "[ERROR] notifications.py no encontrado" -ForegroundColor Red
    exit
}
Write-Host "[OK] notifications.py encontrado" -ForegroundColor Green
Write-Host ""

# Run diagnostic
Write-Host "[*] Ejecutando diagnóstico..." -ForegroundColor Yellow
python PHASE5_DIAGNOSTIC.py
Write-Host ""

# Start the bot
Write-Host "================================================================================================" -ForegroundColor Cyan
Write-Host "[*] INICIANDO BOT..." -ForegroundColor Yellow
Write-Host "================================================================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "El bot está iniciando. Espera 30-60 segundos por la primera señal." -ForegroundColor Cyan
Write-Host "Deberías recibir una notificación en Telegram cuando se genere una señal." -ForegroundColor Cyan
Write-Host ""
Write-Host "Presiona CTRL+C para detener el bot." -ForegroundColor Yellow
Write-Host ""

# Start bot
python main.py

Write-Host ""
Write-Host "================================================================================================" -ForegroundColor Yellow
Write-Host "[*] BOT DETENIDO" -ForegroundColor Yellow
Write-Host "================================================================================================" -ForegroundColor Yellow
