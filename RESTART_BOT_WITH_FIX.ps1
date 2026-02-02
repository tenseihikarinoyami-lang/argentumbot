# PowerShell script to restart the bot with the fix applied

Write-Host "=" -ForegroundColor Green -NoNewline
Write-Host $("`"" * 80) -ForegroundColor Green
Write-Host "[BOT RESTART] Restarting bot with trade execution fix" -ForegroundColor Green
Write-Host "=" -ForegroundColor Green -NoNewline
Write-Host $("`"" * 80) -ForegroundColor Green
Write-Host ""

# Kill any existing Python processes running the bot
Write-Host "[1/4] Stopping any existing bot processes..." -ForegroundColor Yellow
Get-Process python -ErrorAction SilentlyContinue | Where-Object { $_.Path -match "main.py" } | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2

# Verify old process is killed
Write-Host "[2/4] Verifying old process killed..." -ForegroundColor Yellow
$existing = Get-Process python -ErrorAction SilentlyContinue | Where-Object { $_.Path -match "main.py" }
if ($existing) {
    Write-Host "[WARN] Some processes still running. Waiting 3 more seconds..." -ForegroundColor Yellow
    Start-Sleep -Seconds 3
}

# Display fix summary
Write-Host "[3/4] Fix applied:" -ForegroundColor Yellow
Write-Host "  ✅ TradeExecutor imported from trade_executor.py" -ForegroundColor Cyan
Write-Host "  ✅ Trade executor initialized in __init__" -ForegroundColor Cyan
Write-Host "  ✅ Trade execution added to _process_queued_signal()" -ForegroundColor Cyan
Write-Host ""

# Start the bot
Write-Host "[4/4] Starting bot with fix..." -ForegroundColor Yellow
Write-Host ""
Write-Host "🚀 Launching Python bot..." -ForegroundColor Green
Write-Host ""

cd $PSScriptRoot
python main.py

Write-Host ""
Write-Host "Bot stopped. Restart script finished." -ForegroundColor Gray
