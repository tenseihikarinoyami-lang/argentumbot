# Start the bot in a completely detached process
$pythonPath = & python -c "import sys; print(sys.executable)"
$workingDir = "c:\Users\usuario\Documents\2"

# Create a log file for the background process
$logFile = Join-Path $workingDir "bot_background_$(Get-Date -Format 'yyyyMMdd_HHmmss').log"

# Start Python in a completely detached process that ignores Ctrl+C
$startInfo = New-Object System.Diagnostics.ProcessStartInfo
$startInfo.FileName = $pythonPath
$startInfo.Arguments = "main.py"
$startInfo.WorkingDirectory = $workingDir
$startInfo.UseShellExecute = $false
$startInfo.RedirectStandardOutput = $true
$startInfo.RedirectStandardError = $true
$startInfo.CreateNoWindow = $true

# Start the process
$process = [System.Diagnostics.Process]::Start($startInfo)
Write-Host "✅ Bot iniciado en background - PID: $($process.Id)"
Write-Host "📝 Logs: $logFile"

# Capture output in background
$process | Out-Null

# Write initial status
$initMessage = "[$(Get-Date)] Bot iniciado con PID: $($process.Id)"
Add-Content -Path $logFile -Value $initMessage
