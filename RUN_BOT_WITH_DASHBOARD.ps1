# Script para ejecutar el bot y abrir el dashboard automáticamente

Write-Host "`n$('=' * 80)" -ForegroundColor Cyan
Write-Host "ARGENTUM TRADING BOT - STARTUP CON DASHBOARD" -ForegroundColor Cyan
Write-Host "$('=' * 80)`n" -ForegroundColor Cyan

# Paso 1: Verificar Python
Write-Host "[1/4] Verificando Python..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✅ Python encontrado: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Python no está instalado" -ForegroundColor Red
    Write-Host "   Instalar desde: https://www.python.org/downloads/" -ForegroundColor Red
    pause
    exit
}

# Paso 2: Ejecutar diagnóstico
Write-Host "`n[2/4] Ejecutando diagnóstico del sistema..." -ForegroundColor Yellow
Write-Host "   (Verificando bases de datos y configuración)" -ForegroundColor Gray
python DIAGNOSE_HISTORY_DASHBOARD.py
pause

# Paso 3: Aplicar reparaciones si es necesario
Write-Host "`n[3/4] Aplicando reparaciones..." -ForegroundColor Yellow
Write-Host "   (Verificando y reparando la configuración)" -ForegroundColor Gray
python FIX_DASHBOARD_AND_SIGNALS.py
pause

# Paso 4: Iniciar el bot
Write-Host "`n[4/4] Iniciando el bot..." -ForegroundColor Yellow
Write-Host "   🌐 El dashboard estará disponible en: http://localhost:5000" -ForegroundColor Cyan
Write-Host "   📊 Historial en: http://localhost:5000/dashboard_history.html" -ForegroundColor Cyan
Write-Host "   ⏳ Espere a que aparezca el mensaje 'BOT STARTED SUCCESSFULLY'" -ForegroundColor Cyan
Write-Host "`n$('=' * 80)`n" -ForegroundColor Cyan

# Esperar 2 segundos antes de iniciar
Start-Sleep -Seconds 2

# Iniciar el bot en una ventana separada
Start-Process powershell -ArgumentList "python main.py; pause"

# Esperar a que el servidor esté listo
Write-Host "`n⏳ Esperando que el servidor se inicie..." -ForegroundColor Yellow
$attempts = 0
$max_attempts = 30  # 30 segundos máximo

while ($attempts -lt $max_attempts) {
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:5000" -UseBasicParsing -ErrorAction Stop
        Write-Host "✅ Servidor está listo!" -ForegroundColor Green
        break
    } catch {
        $attempts++
        Start-Sleep -Seconds 1
        Write-Host -NoNewline "."
    }
}

if ($attempts -eq $max_attempts) {
    Write-Host "`n⚠️  El servidor tardó más de lo esperado" -ForegroundColor Yellow
}

# Abrir el dashboard en el navegador
Write-Host "`n🌐 Abriendo dashboard..." -ForegroundColor Yellow
Start-Process "http://localhost:5000"

Write-Host "`n✅ Bot iniciado y dashboard abierto" -ForegroundColor Green
Write-Host "   - Cierre esta ventana cuando termine" -ForegroundColor Gray
Write-Host "   - Los logs se mostrarán en la ventana del bot" -ForegroundColor Gray
Write-Host "`n$('=' * 80)`n" -ForegroundColor Cyan

pause
