# ============================================================================
# Comprehensive WebSocket Fix Verification
# ============================================================================
# This script verifies that all WebSocket capture fixes are working correctly
# Run with Chrome and Quotex open!

Write-Host ""
Write-Host "╔════════════════════════════════════════════════════════════════════════╗"
Write-Host "║          VERIFYING WEBSOCKET FIX IMPLEMENTATION                        ║"
Write-Host "╚════════════════════════════════════════════════════════════════════════╝"
Write-Host ""

# Color codes
$green = "Green"
$yellow = "Yellow"
$red = "Red"

# Function to check if Chrome is running
function Check-Chrome {
    $chromeProcess = Get-Process chrome -ErrorAction SilentlyContinue
    if ($chromeProcess) {
        Write-Host "✅ Chrome process is running" -ForegroundColor $green
        
        # Check for debug port
        $netstat = netstat -ano | Select-String "9222"
        if ($netstat) {
            Write-Host "✅ Chrome debug port 9222 is listening" -ForegroundColor $green
            return $true
        } else {
            Write-Host "⚠️  Chrome debug port 9222 is NOT listening - restart Chrome with:" -ForegroundColor $yellow
            Write-Host "   chrome.exe --remote-debugging-port=9222" -ForegroundColor $yellow
            return $false
        }
    } else {
        Write-Host "❌ Chrome is NOT running" -ForegroundColor $red
        Write-Host "   Start Chrome with: chrome.exe --remote-debugging-port=9222" -ForegroundColor $yellow
        return $false
    }
}

# Function to verify Python dependencies
function Check-Dependencies {
    Write-Host ""
    Write-Host "Checking Python dependencies..."
    
    $pythonCheck = python -c "
import sys
print('Python:', sys.version.split()[0])
try:
    import playwright
    print('✅ playwright')
except: print('❌ playwright')
try:
    import asyncio
    print('✅ asyncio')
except: print('❌ asyncio')
try:
    import websocket
    print('✅ websocket')
except: print('⚠️  websocket (optional)')
" 2>&1
    
    Write-Host $pythonCheck
}

# Function to verify code changes
function Check-CodeChanges {
    Write-Host ""
    Write-Host "Verifying critical code changes..."
    
    # Check for _on_frame_navigated method
    $check1 = Select-String -Path "c:\Users\usuario\Documents\2\data_interceptor.py" -Pattern "_on_frame_navigated" -ErrorAction SilentlyContinue
    if ($check1) {
        Write-Host "✅ Navigation listener handler method (_on_frame_navigated) is present" -ForegroundColor $green
    } else {
        Write-Host "❌ Navigation listener handler method is MISSING" -ForegroundColor $red
    }
    
    # Check for framenavigated registration
    $check2 = Select-String -Path "c:\Users\usuario\Documents\2\data_interceptor.py" -Pattern "framenavigated" -ErrorAction SilentlyContinue
    if ($check2) {
        Write-Host "✅ Page navigation listener registration is present" -ForegroundColor $green
    } else {
        Write-Host "❌ Page navigation listener registration is MISSING" -ForegroundColor $red
    }
    
    # Check for _on_frame_received
    $check3 = Select-String -Path "c:\Users\usuario\Documents\2\data_interceptor.py" -Pattern "_on_frame_received" -ErrorAction SilentlyContinue
    if ($check3) {
        Write-Host "✅ WebSocket frame handler (_on_frame_received) is present" -ForegroundColor $green
    } else {
        Write-Host "❌ WebSocket frame handler is MISSING" -ForegroundColor $red
    }
}

# Function to run the actual test
function Run-WebSocketTest {
    Write-Host ""
    Write-Host "╔════════════════════════════════════════════════════════════════════════╗"
    Write-Host "║  RUNNING 90-SECOND WEBSOCKET CAPTURE TEST                             ║"
    Write-Host "║  Keep Chrome and Quotex visible during this test!                      ║"
    Write-Host "╚════════════════════════════════════════════════════════════════════════╝"
    Write-Host ""
    
    # Create a test Python script
    $testScript = @'
import asyncio
import sys
import logging
from datetime import datetime

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)

async def run_test():
    """Test WebSocket capture with comprehensive logging"""
    from playwright.async_api import async_playwright
    from data_interceptor import WebSocketInterceptor
    
    logger.info("=" * 80)
    logger.info("WEBSOCKET FIX VERIFICATION TEST")
    logger.info("=" * 80)
    
    try:
        async with async_playwright() as p:
            # Connect to Chrome
            logger.info("Connecting to Chrome on port 9222...")
            browser = await p.chromium.connect_over_cdp("http://localhost:9222")
            logger.info("✅ Connected to Chrome")
            
            # Get active pages
            pages = browser.contexts[0].pages if browser.contexts else []
            if not pages:
                logger.error("❌ No active pages found in Chrome")
                return False
            
            page = pages[0]
            logger.info(f"✅ Found active page: {page.url[:50]}")
            
            # Check if Quotex is loaded
            if "quotex" not in page.url.lower():
                logger.warning("⚠️  Current page doesn't appear to be Quotex")
                logger.info(f"   Current URL: {page.url}")
            else:
                logger.info("✅ Quotex page detected")
            
            # Setup WebSocket interceptor
            logger.info("")
            logger.info("Setting up WebSocket listener...")
            ws_interceptor = WebSocketInterceptor()
            
            # Setup listener
            await ws_interceptor.setup_websocket_listener(page)
            logger.info("✅ WebSocket listener setup complete")
            
            # Wait for WebSocket data
            logger.info("")
            logger.info("Waiting 90 seconds for WebSocket frames...")
            logger.info("(This tests if the navigation listener and frame handlers work)")
            logger.info("")
            
            for i in range(9):  # 90 seconds = 9 x 10 second intervals
                await asyncio.sleep(10)
                elapsed = (i + 1) * 10
                
                frames_received = ws_interceptor.message_count
                candle_count = sum(len(v) for v in ws_interceptor.candles_cache.values())
                
                logger.info(f"[{elapsed}s] Frames: {frames_received:,} | Candles: {candle_count} | Assets with data: {len(ws_interceptor.candles_cache)}")
                
                # Show sample if data found
                if candle_count > 0 and i == 0:
                    logger.info("  Sample assets found:")
                    for asset in list(ws_interceptor.candles_cache.keys())[:5]:
                        count = len(ws_interceptor.candles_cache[asset])
                        logger.info(f"    - {asset}: {count} candles")
            
            # Final report
            logger.info("")
            logger.info("=" * 80)
            logger.info("TEST RESULTS")
            logger.info("=" * 80)
            
            final_frames = ws_interceptor.message_count
            final_assets = len(ws_interceptor.candles_cache)
            final_candles = sum(len(v) for v in ws_interceptor.candles_cache.values())
            
            logger.info(f"Total WebSocket frames received: {final_frames:,}")
            logger.info(f"Assets with price data: {final_assets}")
            logger.info(f"Total candles cached: {final_candles}")
            
            if final_frames > 100:
                logger.info("✅ PASS: WebSocket frames are being captured!")
            elif final_frames > 0:
                logger.info("⚠️  PARTIAL: Some frames captured but fewer than expected")
            else:
                logger.error("❌ FAIL: No WebSocket frames captured")
                logger.error("   This indicates the fix may not be working")
                logger.error("   Check that:")
                logger.error("   - Chrome is open with Quotex loaded")
                logger.error("   - Chrome has remote debugging enabled on port 9222")
                logger.error("   - Page navigation and WebSocket listeners are re-registering")
            
            logger.info("=" * 80)
            
            await browser.close()
            return final_frames > 0
    
    except Exception as e:
        logger.error(f"❌ Test failed with error: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False

if __name__ == "__main__":
    success = asyncio.run(run_test())
    sys.exit(0 if success else 1)
'@
    
    # Save and run test
    $testScript | Out-File -FilePath "test_websocket_fix_verify.py" -Encoding UTF8
    
    Write-Host "Running Python test..."
    Write-Host ""
    
    python test_websocket_fix_verify.py 2>&1 | Tee-Object -FilePath "websocket_verification_log.txt"
    
    Write-Host ""
    Write-Host "Test output saved to: websocket_verification_log.txt"
}

# Main execution
Write-Host ""
Write-Host "Step 1: Checking Chrome connection..."
Write-Host "─────────────────────────────────────────────────────────────────────────"
if (-not (Check-Chrome)) {
    Write-Host ""
    Write-Host "❌ Chrome is not ready. Please:"
    Write-Host "   1. Open Chrome: chrome.exe --remote-debugging-port=9222"
    Write-Host "   2. Navigate to https://qxbroker.com/es/demo-trade"
    Write-Host "   3. Run this script again"
    exit 1
}

Write-Host ""
Write-Host "Step 2: Checking dependencies..."
Write-Host "─────────────────────────────────────────────────────────────────────────"
Check-Dependencies

Write-Host ""
Write-Host "Step 3: Verifying code changes..."
Write-Host "─────────────────────────────────────────────────────────────────────────"
Check-CodeChanges

Write-Host ""
Write-Host "Step 4: Running WebSocket test..."
Write-Host "─────────────────────────────────────────────────────────────────────────"
Run-WebSocketTest

Write-Host ""
Write-Host "✅ Verification complete!"
Write-Host ""