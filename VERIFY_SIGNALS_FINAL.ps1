# ========================================
# TEST SIGNAL GENERATION - FINAL VERSION
# ========================================

Clear-Host
Write-Host "=============================================================================" 
Write-Host "TESTING SIGNAL GENERATION - Phase 5 Fix"
Write-Host "============================================================================="
Write-Host ""

# Clean old logs
$logFile = "c:\Users\usuario\Documents\2\bot_test_output.log"
if (Test-Path $logFile) {
    Remove-Item $logFile -Force
}

Write-Host "Starting bot for 60 seconds with logging..."
Write-Host ""

# Start bot and redirect output to log file
$pythonScript = @"
import asyncio
import sys
import io
from datetime import datetime
import time

# Ensure UTF-8 output
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Setup file logging
class DualLogger:
    def __init__(self, logfile):
        self.logfile = logfile
        self.terminal = sys.__stdout__
        self.file = open(logfile, 'w', encoding='utf-8')
    
    def write(self, message):
        self.terminal.write(message)
        self.terminal.flush()
        self.file.write(message)
        self.file.flush()
    
    def flush(self):
        self.terminal.flush()
        self.file.flush()
    
    def close(self):
        self.file.close()

# Redirect stdout/stderr
sys.stdout = DualLogger(r'$logFile')
sys.stderr = sys.stdout

try:
    from main import TradingBot
    
    print("[BOT] Starting TradingBot...")
    bot = TradingBot(config_path='config.json')
    
    print("[BOT] Initializing bot components...")
    bot.start()
    
    print("[BOT] Bot is running. Waiting 60 seconds...")
    
    # Wait for 60 seconds
    for i in range(60):
        time.sleep(1)
        if (i+1) % 10 == 0:
            print(f"[BOT] {60-i-1} seconds remaining...")
    
    print("[BOT] Test complete. Stopping...")
    
except Exception as e:
    import traceback
    print(f"[ERROR] {e}")
    traceback.print_exc()
finally:
    if isinstance(sys.stdout, DualLogger):
        sys.stdout.close()
"@

# Save Python script
$pythonFile = "c:\Users\usuario\Documents\2\run_test_bot.py"
Set-Content -Path $pythonFile -Value $pythonScript -Encoding UTF8

# Execute Python script
python $pythonFile

Write-Host ""
Write-Host "============================================================================="
Write-Host "ANALYZING RESULTS"
Write-Host "============================================================================="
Write-Host ""

# Check if log file exists
if (-not (Test-Path $logFile)) {
    Write-Host "[FAIL] Log file not created!" -ForegroundColor Red
    exit 1
}

$logContent = Get-Content $logFile -Raw

# Count metrics
$cycleCount = [regex]::Matches($logContent, "\[CYCLE\]").Count
$analysisCount = [regex]::Matches($logContent, "\[ANALYSIS\]").Count
$callback5of5 = [regex]::Matches($logContent, "\[5/5\]").Count
$signalCount = [regex]::Matches($logContent, "Signal detected").Count
$wsDataCount = [regex]::Matches($logContent, "\[WS-TICKER\]").Count
$autoAssetCount = [regex]::Matches($logContent, "\[AUTO-ASSET\]").Count

Write-Host "METRICS:"
Write-Host "   Cycles detected:         $cycleCount"
Write-Host "   Analysis attempts:       $analysisCount"
Write-Host "   Callback executions:     $callback5of5"
Write-Host "   Signals generated:       $signalCount" -ForegroundColor Green
Write-Host "   WebSocket frames:        $wsDataCount"
Write-Host "   Auto-asset calls:        $autoAssetCount"
Write-Host ""

Write-Host "KEY INDICATORS:"
Write-Host ""

if ($autoAssetCount -gt 0) {
    Write-Host "   [OK] Auto-asset discovery running (background)" -ForegroundColor Green
} else {
    Write-Host "   [INFO] No auto-asset discovery logged" -ForegroundColor Yellow
}

if ($cycleCount -gt 5) {
    Write-Host "   [OK] Asset cycling active ($cycleCount cycles)" -ForegroundColor Green
} elseif ($cycleCount -gt 0) {
    Write-Host "   [WARN] Asset cycling detected but limited ($cycleCount cycles)" -ForegroundColor Yellow
} else {
    Write-Host "   [FAIL] Asset cycling NOT started" -ForegroundColor Red
}

if ($analysisCount -gt 5) {
    Write-Host "   [OK] Analysis pipeline active ($analysisCount attempts)" -ForegroundColor Green
} elseif ($analysisCount -gt 0) {
    Write-Host "   [WARN] Analysis triggered but limited ($analysisCount attempts)" -ForegroundColor Yellow
} else {
    Write-Host "   [FAIL] Analysis NOT triggered" -ForegroundColor Red
}

if ($signalCount -gt 0) {
    Write-Host "   [OK] Signal generation WORKING ($signalCount signals)" -ForegroundColor Green
} else {
    Write-Host "   [FAIL] Signal generation NOT working" -ForegroundColor Red
}

if ($wsDataCount -gt 100) {
    Write-Host "   [OK] WebSocket data flowing ($wsDataCount frames)" -ForegroundColor Green
} elseif ($wsDataCount -gt 10) {
    Write-Host "   [WARN] WebSocket data limited ($wsDataCount frames)" -ForegroundColor Yellow
} else {
    Write-Host "   [FAIL] WebSocket data not captured" -ForegroundColor Red
}

Write-Host ""
Write-Host "LOG TAIL (Last 60 lines):"
Write-Host "============================================================================="
Write-Host ""

Get-Content $logFile -Tail 60 | ForEach-Object {
    if ($_ -match "Signal|signal generated") {
        Write-Host $_ -ForegroundColor Green
    } elseif ($_ -match "ERROR|FAIL|CRITICAL") {
        Write-Host $_ -ForegroundColor Red
    } elseif ($_ -match "\[CYCLE\]|\[ANALYSIS\]|\[5/5\]") {
        Write-Host $_ -ForegroundColor Cyan
    } else {
        Write-Host $_
    }
}

Write-Host ""
Write-Host "============================================================================="
Write-Host ""

# Final summary
if ($signalCount -gt 0) {
    Write-Host "[FINAL] SUCCESS - Signal generation is WORKING" -ForegroundColor Green
    Write-Host "   $signalCount signals generated in 60 seconds"
} elseif ($cycleCount -gt 0 -and $analysisCount -gt 0) {
    Write-Host "[FINAL] PARTIAL SUCCESS - Asset cycling and analysis active" -ForegroundColor Yellow
    Write-Host "   Pipeline is working but no signals yet (may need more data)"
} elseif ($cycleCount -gt 0) {
    Write-Host "[FINAL] ISSUE - Asset cycling works but analysis not triggered" -ForegroundColor Yellow
} else {
    Write-Host "[FINAL] CRITICAL - Asset cycling not started" -ForegroundColor Red
    Write-Host "   Possible issue: Bot initialization still blocking"
}

Write-Host ""
Write-Host "Full logs: $logFile"
Write-Host ""

# Cleanup
Remove-Item $pythonFile -Force -ErrorAction SilentlyContinue