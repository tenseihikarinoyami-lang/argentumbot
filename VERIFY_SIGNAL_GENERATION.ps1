# ========================================
# TEST SIGNAL GENERATION - PHASE 5 FIX
# ========================================

Clear-Host
Write-Host "============================================================================="
Write-Host "TESTING SIGNAL GENERATION (Phase 5 Fix)" -ForegroundColor Green
Write-Host "============================================================================="
Write-Host ""
Write-Host "PRE-TEST REQUIREMENTS:"
Write-Host "   1. Chrome running with: chrome.exe --remote-debugging-port=9222"
Write-Host "   2. Quotex tab OPEN and VISIBLE"
Write-Host "   3. Session 60 seconds"
Write-Host ""

# Clean old logs
if (Test-Path "bot_output.log") {
    Remove-Item "bot_output.log" -Force
}

Write-Host "Starting bot in 3 seconds..." -ForegroundColor Yellow
Start-Sleep -Seconds 3

# Start bot in background
Write-Host "Running bot for 60 seconds..." -ForegroundColor Cyan
$process = Start-Process python -ArgumentList "run_bot.py" -PassThru -NoNewWindow -ErrorAction SilentlyContinue

# Wait 60 seconds
for ($i = 60; $i -gt 0; $i--) {
    Write-Host -NoNewline "`rTime remaining: $i seconds... "
    Start-Sleep -Seconds 1
}
Write-Host "`r                                     `r" -NoNewline

# Kill bot
Write-Host "Stopping bot..." -ForegroundColor Yellow
try {
    Stop-Process -Id $process.Id -Force -ErrorAction SilentlyContinue
} catch {
    # Process already ended
}

Start-Sleep -Seconds 2

# Analyze logs
Write-Host ""
Write-Host "============================================================================="
Write-Host "ANALYZING LOG RESULTS" -ForegroundColor Green
Write-Host "============================================================================="
Write-Host ""

if (-not (Test-Path "bot_output.log")) {
    Write-Host "ERROR: bot_output.log not found!" -ForegroundColor Red
    exit 1
}

$logContent = Get-Content "bot_output.log" -Raw

# Count key metrics
$cycleCount = [regex]::Matches($logContent, "\[CYCLE\]").Count
$analysisCount = [regex]::Matches($logContent, "\[ANALYSIS\]").Count
$callbackCount = [regex]::Matches($logContent, "\[5/5\] Calling on_candle_closed").Count
$signalCount = [regex]::Matches($logContent, "Signal detected|signal generated").Count
$wsDataCount = [regex]::Matches($logContent, "\[WS-TICKER\]").Count
$errorCount = [regex]::Matches($logContent, "ERROR|CRITICAL").Count

Write-Host "METRICS:"
Write-Host ""
Write-Host "   Asset Cycling:           $cycleCount cycles"
Write-Host "   Analysis Executions:     $analysisCount attempts"
Write-Host "   Callbacks Triggered:     $callbackCount calls"
Write-Host "   Signals Generated:       $signalCount" -ForegroundColor Green
Write-Host "   WebSocket Data Frames:   $wsDataCount frames"
Write-Host "   Errors/Warnings:         $errorCount"
Write-Host ""

# Check for critical issues
Write-Host "DIAGNOSTIC CHECKS:"
Write-Host ""

if ($logContent -match "Chrome") {
    Write-Host "   [OK] Chrome connection: ACTIVE" -ForegroundColor Green
} else {
    Write-Host "   [FAIL] Chrome connection: NOT FOUND" -ForegroundColor Red
}

if ($logContent -match "\[AUTO-ASSET\]") {
    Write-Host "   [OK] Auto-asset discovery: RUNNING" -ForegroundColor Green
} else {
    Write-Host "   [WARN] Auto-asset discovery: Not detected" -ForegroundColor Yellow
}

if ($cycleCount -gt 0) {
    Write-Host "   [OK] Asset cycling: WORKING ($cycleCount cycles)" -ForegroundColor Green
} else {
    Write-Host "   [FAIL] Asset cycling: NOT STARTED" -ForegroundColor Red
}

if ($analysisCount -gt 0) {
    Write-Host "   [OK] Analysis pipeline: ACTIVE ($analysisCount attempts)" -ForegroundColor Green
} else {
    Write-Host "   [WARN] Analysis pipeline: Not triggered" -ForegroundColor Yellow
}

if ($signalCount -gt 0) {
    Write-Host "   [OK] Signal generation: SUCCESS ($signalCount signals)" -ForegroundColor Green
} else {
    Write-Host "   [FAIL] Signal generation: FAILED (no signals)" -ForegroundColor Red
}

if ($wsDataCount -gt 100) {
    Write-Host "   [OK] WebSocket data: FLOWING ($wsDataCount frames)" -ForegroundColor Green
} else {
    Write-Host "   [WARN] WebSocket data: LOW ($wsDataCount frames)" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "============================================================================="
Write-Host "DETAILED LOG TAIL (Last 50 lines):" -ForegroundColor Green
Write-Host "============================================================================="
Write-Host ""

$lastLines = @(Get-Content "bot_output.log" -Tail 50)
$lastLines | ForEach-Object {
    if ($_ -match "Signal|signal") {
        Write-Host $_ -ForegroundColor Green
    } elseif ($_ -match "ERROR|CRITICAL") {
        Write-Host $_ -ForegroundColor Red
    } elseif ($_ -match "\[CYCLE\]|\[ANALYSIS\]") {
        Write-Host $_ -ForegroundColor Cyan
    } else {
        Write-Host $_
    }
}

Write-Host ""
Write-Host "============================================================================="

# Final verdict
Write-Host ""
if ($signalCount -gt 0) {
    Write-Host "[SUCCESS] Signal generation is working!" -ForegroundColor Green
    Write-Host "   Generated $signalCount signals in 60 seconds"
} elseif ($cycleCount -gt 0 -and $analysisCount -gt 0) {
    Write-Host "[PARTIAL] Asset cycling and analysis active but no signals yet" -ForegroundColor Yellow
} elseif ($cycleCount -gt 0) {
    Write-Host "[ISSUE] Asset cycling works but analysis not triggered" -ForegroundColor Yellow
} else {
    Write-Host "[CRITICAL] Asset cycling not started - bot may still be initializing" -ForegroundColor Red
}

Write-Host ""
Write-Host "Full logs available in: bot_output.log" -ForegroundColor Cyan
Write-Host ""