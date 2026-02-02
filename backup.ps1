$base = 'C:\Users\usuario\Documents\2'
$backup_root = Join-Path $base 'respaldo'
$timestamp = (Get-Date).ToString('yyyy-MM-dd_HH-mm-ss')
$backup_dir = Join-Path $backup_root "argentum_$timestamp"

# Create backup directory
New-Item -ItemType Directory -Path $backup_dir -Force | Out-Null

Write-Host "[OK] Carpeta de backup creada: $backup_dir"

# Files to backup
$files = @(
    'main.py'
    'database.py'
    'signal_generator.py'
    'ml_model.py'
    'signal_evaluator.py'
    'web_interface.py'
    'web_interface_history.py'
    'dashboard_history.html'
    'notifications.py'
    'account_risk_manager.py'
    'config.json'
    'indicators.py'
    'position_sizer.py'
    'broker_capture.py'
    'reinforcement_learning_agent.py'
    'deep_learning_lstm.py'
)

$count = 0
foreach ($file in $files) {
    $src = Join-Path $base $file
    $dst = Join-Path $backup_dir $file
    if (Test-Path $src) {
        Copy-Item -Path $src -Destination $dst -Force
        Write-Host "[OK] $file"
        $count++
    }
}

Write-Host ""
Write-Host "[SUMMARY]"
Write-Host "Archivos respaldados: $count"
Write-Host "Ubicacion: $backup_dir"
Write-Host ""
Write-Host "[SUCCESS] BACKUP COMPLETADO"
