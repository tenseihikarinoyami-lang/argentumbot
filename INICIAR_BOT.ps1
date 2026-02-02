# Script PowerShell para iniciar el bot con dashboard automático

Write-Host "`n$('═' * 80)" -ForegroundColor Cyan
Write-Host "                    🚀 INICIANDO ARGENTUM TRADING BOT" -ForegroundColor Cyan
Write-Host "$('═' * 80)`n" -ForegroundColor Cyan

# Verificar Python
Write-Host "[1/3] Verificando Python..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✅ Python encontrado: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Python no está instalado" -ForegroundColor Red
    Write-Host "   Descargar desde: https://www.python.org/downloads/" -ForegroundColor Red
    pause
    exit
}

# Ejecutar launcher con correcciones automáticas
Write-Host "`n[2/3] Ejecutando verificación automática..." -ForegroundColor Yellow
python launcher.py
$botExitCode = $LASTEXITCODE

if ($botExitCode -ne 0) {
    Write-Host "`n❌ Error durante la inicialización" -ForegroundColor Red
    pause
    exit
}

# El launcher ejecuta main.py directamente
pause
