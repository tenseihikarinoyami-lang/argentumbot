# Script to start the bot in AUTO mode with proper capital management
# Este script inicia el bot en modo completamente automático

param(
    [string]$Capital = "10000",
    [string]$Mode = "AUTO"
)

Write-Host "`n" -ForegroundColor Cyan
Write-Host "╔════════════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║     🚀 STARTING BOT IN AUTO MODE WITH CAPITAL MANAGEMENT      ║" -ForegroundColor Cyan
Write-Host "╚════════════════════════════════════════════════════════════════╝" -ForegroundColor Cyan
Write-Host "`n"

# Check if Chrome is running
Write-Host "📋 Checking Chrome connection..." -ForegroundColor Yellow
$chromeProcess = Get-Process -Name "chrome" -ErrorAction SilentlyContinue
if ($null -eq $chromeProcess) {
    Write-Host "⚠️  Chrome is not running. Attempting to start Chrome with debugging port..." -ForegroundColor Yellow
    Write-Host ""
    
    # Start Chrome with remote debugging
    $chromePath = "C:\Program Files\Google\Chrome\Application\chrome.exe"
    if (Test-Path $chromePath) {
        Write-Host "Launching: $chromePath --remote-debugging-port=9222" -ForegroundColor Cyan
        & $chromePath --remote-debugging-port=9222 | Out-Null
        Write-Host "✓ Chrome started with debugging port 9222" -ForegroundColor Green
        Write-Host "⏳ Waiting 5 seconds for Chrome to fully load..." -ForegroundColor Yellow
        Start-Sleep -Seconds 5
    } else {
        Write-Host "✗ Chrome not found at: $chromePath" -ForegroundColor Red
        Write-Host "Please start Chrome manually with: chrome.exe --remote-debugging-port=9222" -ForegroundColor Yellow
        exit 1
    }
} else {
    Write-Host "✓ Chrome is running" -ForegroundColor Green
}

Write-Host "`n"
Write-Host "💰 CAPITAL CONFIGURATION:" -ForegroundColor Cyan
Write-Host "   Trading Capital: `$$Capital" -ForegroundColor Green
Write-Host "   Capital per Trade (10%): `$$([int]$Capital * 0.10)" -ForegroundColor Green
Write-Host "   Operation Mode: $Mode" -ForegroundColor Green

Write-Host "`n"
Write-Host "🎯 STARTING BOT..." -ForegroundColor Yellow
Write-Host "   - Mode: $Mode" -ForegroundColor Cyan
Write-Host "   - Capital: `$$Capital" -ForegroundColor Cyan
Write-Host "   - Timestamp: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor Cyan

Write-Host "`n"
Write-Host "⏳ Initializing bot (this may take 10-30 seconds)..." -ForegroundColor Yellow

# Run the main bot
python main.py --capital $Capital --mode $Mode 2>&1 | Tee-Object -FilePath "bot_run_$(Get-Date -Format 'yyyyMMdd_HHmmss').log"

Write-Host "`n"
Write-Host "✓ Bot execution completed" -ForegroundColor Green
Write-Host "📄 Log files have been saved to bot_run_*.log" -ForegroundColor Cyan

Write-Host "`n"
