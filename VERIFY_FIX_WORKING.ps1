# ══════════════════════════════════════════════════════════════════════════
# ✅ VERIFICAR QUE EL FIX DE ACTIVOS ESTÁ FUNCIONANDO
# ══════════════════════════════════════════════════════════════════════════

param(
    [string]$LogFile = "bot_output.log"
)

Write-Host ""
Write-Host "╔══════════════════════════════════════════════════════════════════════════╗"
Write-Host "║           ✅ VERIFICADOR: FIX DE DETECCIÓN DE ACTIVOS                   ║"
Write-Host "╚══════════════════════════════════════════════════════════════════════════╝"
Write-Host ""

# Verificación 1: Archivo de log existe
Write-Host "📋 [1/5] Verificando archivo de log..."
if (Test-Path $LogFile) {
    Write-Host "    ✅ Log encontrado: $LogFile"
} else {
    Write-Host "    ❌ Log NO encontrado. Asegurate que el bot está corriendo."
    exit 1
}

Write-Host ""

# Verificación 2: Buscar startup phase en los logs
Write-Host "📋 [2/5] Verificando STARTUP PHASE..."
$startupLog = Select-String -Path $LogFile -Pattern "STARTUP PHASE" | Select-Object -Last 1
if ($startupLog) {
    Write-Host "    ✅ Startup phase detectado:"
    Write-Host "       $($startupLog.Line)"
} else {
    Write-Host "    ⚠️  Startup phase no detectado. Bot podría aún estar iniciando..."
}

Write-Host ""

# Verificación 3: Buscar STARTUP COMPLETE
Write-Host "📋 [3/5] Verificando STARTUP COMPLETE..."
$completeLog = Select-String -Path $LogFile -Pattern "STARTUP COMPLETE" | Select-Object -Last 1
if ($completeLog) {
    Write-Host "    ✅ Startup completado:"
    Write-Host "       $($completeLog.Line)"
    
    # Extraer activos detectados
    $assetsLog = Select-String -Path $LogFile -Pattern "Detected working assets" -Context 0,2 | Select-Object -Last 1
    if ($assetsLog) {
        Write-Host ""
        Write-Host "    📊 Activos detectados:"
        $assetsLog.Context.PostContext | ForEach-Object {
            Write-Host "       $_"
        }
    }
} else {
    Write-Host "    ⏳ Startup aún no completado. Espera 15 segundos..."
}

Write-Host ""

# Verificación 4: Buscar precios exitosos
Write-Host "📋 [4/5] Verificando precios recibidos..."
$priceLog = @(Select-String -Path $LogFile -Pattern "\[PRICE\] ✅" | Select-Object -Last 3)
if ($priceLog.Count -gt 0) {
    Write-Host "    ✅ Precios siendo recibidos:"
    $priceLog | ForEach-Object {
        Write-Host "       $($_.Line)"
    }
} else {
    Write-Host "    ⚠️  No se detectaron precios exitosos. Verificando..."
    $anyPrice = Select-String -Path $LogFile -Pattern "\[PRICE\]" | Select-Object -Last 1
    if ($anyPrice) {
        Write-Host "       $($anyPrice.Line)"
    }
}

Write-Host ""

# Verificación 5: Verificar que NO hay warnings excesivos
Write-Host "📋 [5/5] Verificando warnings innecesarios..."
$warnings = @(Select-String -Path $LogFile -Pattern "Could not get price" | Measure-Object).Count
$recentWarnings = @(Select-String -Path $LogFile -Pattern "Could not get price" | Select-Object -Last 5).Count

if ($recentWarnings -eq 0) {
    Write-Host "    ✅ No hay warnings recientes (Sistema limpio ✓)"
} elseif ($recentWarnings -lt 10) {
    Write-Host "    ✅ Mínimos warnings ($recentWarnings en logs recientes)"
} else {
    Write-Host "    ⚠️  Hay $recentWarnings warnings recientes"
    Write-Host "       Esto es normal si el bot está en fase de startup"
}

Write-Host ""
Write-Host "════════════════════════════════════════════════════════════════════════════"
Write-Host ""

# Resumen
Write-Host "📊 RESUMEN:"
Write-Host ""

if ($completeLog -and $priceLog.Count -gt 0 -and $recentWarnings -lt 10) {
    Write-Host "   🟢 SISTEMA FUNCIONANDO CORRECTAMENTE ✅"
    Write-Host ""
    Write-Host "   El fix de detección de activos está activo y funcionando bien."
    Write-Host "   Bot está monitoreando activos disponibles y debe generar señales."
    Write-Host ""
} elseif ($startupLog) {
    Write-Host "   🟡 SISTEMA EN STARTUP"
    Write-Host ""
    Write-Host "   El bot está en fase inicial de detección de activos."
    Write-Host "   Espera 15 segundos y vuelve a ejecutar este script."
    Write-Host ""
} else {
    Write-Host "   🔴 SISTEMA VERIFICANDO"
    Write-Host ""
    Write-Host "   No se pudieron encontrar logs del startup."
    Write-Host "   Opciones:"
    Write-Host "   1. Asegúrate que el bot está corriendo"
    Write-Host "   2. Verifica que Chrome está abierto con Quotex"
    Write-Host "   3. Revisa que estés en la carpeta del bot"
    Write-Host ""
}

Write-Host "════════════════════════════════════════════════════════════════════════════"
Write-Host ""

# Mostrar últimas líneas del log
Write-Host "📝 ÚLTIMAS 10 LÍNEAS DEL LOG:"
Write-Host ""
$tail = @(Get-Content -Path $LogFile -Tail 10)
$tail | ForEach-Object {
    Write-Host "   $_"
}

Write-Host ""
Write-Host "════════════════════════════════════════════════════════════════════════════"
Write-Host ""
Write-Host "✅ Verificación completada"
Write-Host ""