# PowerShell script to run automated test for 5+ signals with Telegram

Write-Host ""
Write-Host "================================================================================================" -ForegroundColor Cyan
Write-Host "[TEST AUTOMATIZADO] PRUEBA DE 5+ SENALES CON TELEGRAM NOTIFICATIONS" -ForegroundColor Cyan
Write-Host "================================================================================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "Este script ejecutara:" -ForegroundColor Yellow
Write-Host "  1. Iniciara el bot en background" -ForegroundColor Yellow
Write-Host "  2. Esperara a que genere 5+ senales" -ForegroundColor Yellow
Write-Host "  3. Monitoreara el envio a Telegram" -ForegroundColor Yellow
Write-Host "  4. Verificara los resultados en database" -ForegroundColor Yellow
Write-Host "  5. Generara reporte final" -ForegroundColor Yellow
Write-Host ""

Write-Host "Duracion estimada: 5-10 minutos" -ForegroundColor Cyan
Write-Host ""

# Check Python
Write-Host "[*] Verificando Python..." -ForegroundColor Yellow
python --version
if ($LASTEXITCODE -ne 0) {
    Write-Host "[ERROR] Python no encontrado" -ForegroundColor Red
    exit
}

Write-Host "[OK] Python disponible" -ForegroundColor Green
Write-Host ""

# Run test
Write-Host "================================================================================================" -ForegroundColor Cyan
Write-Host "[*] INICIANDO PRUEBA AUTOMATIZADA..." -ForegroundColor Yellow
Write-Host "================================================================================================" -ForegroundColor Cyan
Write-Host ""

python TEST_5_SIGNALS_AUTOMATED.py

Write-Host ""
Write-Host "================================================================================================" -ForegroundColor Cyan
Write-Host "[OK] PRUEBA COMPLETADA" -ForegroundColor Green
Write-Host "================================================================================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "Proximos pasos:" -ForegroundColor Yellow
Write-Host "  1. Revisa Telegram para verificar que recibiste notificaciones" -ForegroundColor Yellow
Write-Host "  2. Accede a http://localhost:5000/history para ver el historico" -ForegroundColor Yellow
Write-Host "  3. Verifica los resultados en el reporte anterior" -ForegroundColor Yellow
Write-Host ""
