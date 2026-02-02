"""
Complete DOM Price Extraction Testing and Validation Script
Tests all price extraction strategies with real browser data
"""

import asyncio
import time
from playwright.async_api import async_playwright, Page
from datetime import datetime
from logger_config import setup_logger

logger = setup_logger(__name__)

async def test_price_extraction_comprehensive():
    """
    Test comprehensive price extraction from Quotex platform.
    """
    logger.info("\n" + "="*80)
    logger.info("[TEST] Starting Comprehensive DOM Price Extraction Test")
    logger.info("="*80 + "\n")
    
    try:
        # Connect to existing browser on port 9222
        async with async_playwright() as pw:
            logger.info("[BROWSER] Connecting to Chrome on port 9222...")
            browser = await pw.chromium.connect_over_cdp('http://localhost:9222')
            context = browser.contexts[0]
            
            # Get the first page with Quotex
            page = None
            for p in context.pages:
                url = p.url.lower()
                if 'quotex' in url or 'qxbroker' in url:
                    page = p
                    break
            
            if not page:
                logger.error("[ERROR] No Quotex page found in browser")
                return False
            
            logger.info(f"[PAGE] Found Quotex at: {page.url}")
            logger.info(f"[TITLE] Page title: {await page.title()}")
            
            await page.bring_to_front()
            await asyncio.sleep(2)
            
            # =====================================================================
            # TEST 1: Extract current asset
            # =====================================================================
            logger.info("\n[TEST 1] Getting Current Asset...")
            current_asset = await get_current_asset(page)
            logger.info(f"   Current asset: {current_asset}")
            
            # =====================================================================
            # TEST 2: Extract current payout
            # =====================================================================
            logger.info("\n[TEST 2] Getting Payout Percentage...")
            payout = await get_asset_payout(page, current_asset)
            logger.info(f"   Payout: {payout}%")
            
            # =====================================================================
            # TEST 3: Navigate to asset with payout >80%
            # =====================================================================
            if payout < 80:
                logger.info("\n[TEST 3] Current asset has low payout, finding one with >80%...")
                candidates = [
                    "USD/BDT (OTC)",
                    "USD/BRL (OTC)",
                    "NZD/CAD (OTC)",
                    "EUR/USD",
                ]
                
                for asset in candidates:
                    payout = await get_asset_payout(page, asset)
                    logger.info(f"   {asset}: {payout}%")
                    
                    if payout >= 80:
                        logger.info(f"   ✅ Found {asset} with {payout}% - Navigating...")
                        await navigate_to_asset(page, asset)
                        await asyncio.sleep(3)
                        break
            
            # =====================================================================
            # TEST 4: Extract Price from DOM - Multiple Strategies
            # =====================================================================
            logger.info("\n[TEST 4] Testing Price Extraction Strategies...\n")
            
            # Strategy 1: Direct text search
            logger.info("   [STRATEGY 1] Direct text search in page content...")
            price_1 = await extract_price_strategy_1(page)
            if price_1:
                logger.info(f"      ✅ Found price: {price_1}")
            else:
                logger.info(f"      ❌ No price found")
            
            # Strategy 2: Element search
            logger.info("   [STRATEGY 2] Searching price elements...")
            price_2 = await extract_price_strategy_2(page)
            if price_2:
                logger.info(f"      ✅ Found price: {price_2}")
            else:
                logger.info(f"      ❌ No price found")
            
            # Strategy 3: SVG elements
            logger.info("   [STRATEGY 3] Searching SVG elements...")
            price_3 = await extract_price_strategy_3(page)
            if price_3:
                logger.info(f"      ✅ Found price: {price_3}")
            else:
                logger.info(f"      ❌ No price found")
            
            # Strategy 4: All strategies combined
            logger.info("   [STRATEGY 4] Running COMPLETE extraction script...")
            price_4 = await extract_price_complete(page)
            if price_4:
                logger.info(f"      ✅ Found price: {price_4}")
            else:
                logger.info(f"      ❌ No price found")
            
            # =====================================================================
            # TEST 5: Screenshot Capture
            # =====================================================================
            logger.info("\n[TEST 5] Capturing Screenshot...")
            screenshot = await page.screenshot()
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            screenshot_path = f"c:\\Users\\usuario\\Documents\\2\\test_screenshot_{timestamp}.png"
            
            with open(screenshot_path, 'wb') as f:
                f.write(screenshot)
            logger.info(f"   ✅ Screenshot saved: {screenshot_path}")
            
            # =====================================================================
            # TEST 6: Get all available assets with payouts
            # =====================================================================
            logger.info("\n[TEST 6] Scanning Available Assets...")
            assets_and_payouts = await scan_assets_with_payouts(page)
            
            logger.info("   Assets with payout >80%:")
            for asset, payout in sorted(assets_and_payouts.items(), key=lambda x: x[1], reverse=True):
                if payout >= 80:
                    logger.info(f"      ✅ {asset}: {payout}%")
            
            logger.info("\n   Assets with payout 70-80%:")
            for asset, payout in sorted(assets_and_payouts.items(), key=lambda x: x[1], reverse=True):
                if 70 <= payout < 80:
                    logger.info(f"      ⚠️  {asset}: {payout}%")
            
            # =====================================================================
            # SUMMARY
            # =====================================================================
            logger.info("\n" + "="*80)
            logger.info("[SUMMARY] Price Extraction Test Results:")
            logger.info(f"   Strategy 1 (Text): {'✅ PASS' if price_1 else '❌ FAIL'}")
            logger.info(f"   Strategy 2 (Elements): {'✅ PASS' if price_2 else '❌ FAIL'}")
            logger.info(f"   Strategy 3 (SVG): {'✅ PASS' if price_3 else '❌ FAIL'}")
            logger.info(f"   Strategy 4 (Complete): {'✅ PASS' if price_4 else '❌ FAIL'}")
            logger.info("="*80 + "\n")
            
            if price_4:
                logger.info(f"✅ SUCCESS: Real price {price_4} extracted from DOM!")
                return True
            else:
                logger.warning("❌ FAILURE: Could not extract price from DOM")
                return False
    
    except Exception as e:
        logger.error(f"[ERROR] Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def get_current_asset(page: Page) -> str:
    """Get the currently displayed asset from the page."""
    try:
        script = r"""
        () => {
            // Try to find asset name in various places
            const patterns = [
                /([A-Z]{3}\/[A-Z]{3}\s*\(OTC\))/i,
                /([A-Z]{3}\/[A-Z]{3})/i,
            ];
            
            const text = document.body.innerText;
            for (const pattern of patterns) {
                const match = text.match(pattern);
                if (match) return match[0];
            }
            
            return null;
        }
        """
        result = await page.evaluate(script)
        return result or "Unknown"
    except Exception as e:
        logger.error(f"Error getting current asset: {e}")
        return "Unknown"

async def get_asset_payout(page: Page, asset: str) -> int:
    """Get the payout percentage for an asset."""
    try:
        # Search for asset in page text and extract payout
        script = f"""
        () => {{
            const text = document.body.innerText;
            const assetPattern = new RegExp("{asset}", "i");
            
            if (assetPattern.test(text)) {{
                // Try to find a percentage near the asset name
                const matches = text.match(/([0-9]{{1,3}})%/g);
                if (matches) {{
                    // Return the highest percentage found (likely the payout)
                    return Math.max(...matches.map(m => parseInt(m)));
                }}
            }}
            return 0;
        }}
        """
        result = await page.evaluate(script)
        return result or 0
    except Exception as e:
        logger.error(f"Error getting payout: {e}")
        return 0

async def navigate_to_asset(page: Page, asset: str) -> bool:
    """Navigate to a specific asset on the page."""
    try:
        script = f"""
        () => {{
            // Click on asset search/navigation
            const searchInputs = document.querySelectorAll('input[placeholder*="Search"], input[placeholder*="Buscar"]');
            if (searchInputs.length > 0) {{
                const input = searchInputs[0];
                input.focus();
                input.value = "{asset}";
                input.dispatchEvent(new Event('input', {{ bubbles: true }}));
                
                // Wait for dropdown and click first result
                return new Promise(resolve => {{
                    setTimeout(() => {{
                        const items = document.querySelectorAll('[class*="item"], [class*="option"]');
                        if (items.length > 0) {{
                            items[0].click();
                            resolve(true);
                        }} else {{
                            resolve(false);
                        }}
                    }}, 500);
                }});
            }}
            return false;
        }}
        """
        result = await page.evaluate(script)
        return result
    except Exception as e:
        logger.error(f"Error navigating to asset: {e}")
        return False

async def extract_price_strategy_1(page: Page):
    """Strategy 1: Direct text pattern matching."""
    try:
        script = """
        () => {
            const text = document.body.innerText;
            // Match prices like 0.76000, 1.23456, etc.
            const matches = text.match(/\\b([0-9]{1,6}\\.[0-9]{4,6})\\b/g);
            if (matches) {
                for (const priceStr of matches) {
                    const price = parseFloat(priceStr);
                    if (price > 0.0001 && price < 10000) {
                        return price;
                    }
                }
            }
            return null;
        }
        """
        result = await page.evaluate(script)
        return result
    except Exception as e:
        logger.error(f"Strategy 1 error: {e}")
        return None

async def extract_price_strategy_2(page: Page):
    """Strategy 2: Element-based search."""
    try:
        script = """
        () => {
            const elements = document.querySelectorAll('[class*="price"], [class*="Price"], span, div, p');
            for (const el of elements) {
                const text = el.textContent.trim();
                const match = text.match(/\\b([0-9]{1,6}\\.[0-9]{3,6})\\b/);
                if (match) {
                    const price = parseFloat(match[1]);
                    if (price > 0.0001 && price < 10000) {
                        return price;
                    }
                }
            }
            return null;
        }
        """
        result = await page.evaluate(script)
        return result
    except Exception as e:
        logger.error(f"Strategy 2 error: {e}")
        return None

async def extract_price_strategy_3(page: Page):
    """Strategy 3: SVG element search."""
    try:
        script = """
        () => {
            const svgElements = document.querySelectorAll('svg text, svg tspan');
            let prices = [];
            
            svgElements.forEach(el => {
                const text = el.textContent.trim();
                const price = parseFloat(text);
                if (!isNaN(price) && price > 0.001 && price < 10000) {
                    prices.push(price);
                }
            });
            
            if (prices.length > 0) {
                return Math.max(...prices);
            }
            return null;
        }
        """
        result = await page.evaluate(script)
        return result
    except Exception as e:
        logger.error(f"Strategy 3 error: {e}")
        return None

async def extract_price_complete(page: Page):
    """Strategy 4: Complete extraction with all methods."""
    try:
        script = """
        () => {
            // Method 1: Text search
            let text = document.body.innerText;
            let matches = text.match(/\\b([0-9]{1,6}\\.[0-9]{4,6})\\b/g);
            if (matches) {
                for (const priceStr of matches) {
                    const price = parseFloat(priceStr);
                    if (price > 0.0001 && price < 10000) {
                        return price;
                    }
                }
            }
            
            // Method 2: Element search
            let elements = document.querySelectorAll('[class*="price"], [class*="Price"], span, div');
            for (const el of elements) {
                const text = el.textContent.trim();
                const match = text.match(/\\b([0-9]{1,6}\\.[0-9]{3,6})\\b/);
                if (match) {
                    const price = parseFloat(match[1]);
                    if (price > 0.0001 && price < 10000) {
                        return price;
                    }
                }
            }
            
            // Method 3: SVG
            let svgElements = document.querySelectorAll('svg text, svg tspan');
            let prices = [];
            svgElements.forEach(el => {
                const text = el.textContent.trim();
                const price = parseFloat(text);
                if (!isNaN(price) && price > 0.001 && price < 10000) {
                    prices.push(price);
                }
            });
            if (prices.length > 0) {
                return Math.max(...prices);
            }
            
            return null;
        }
        """
        result = await page.evaluate(script)
        return result
    except Exception as e:
        logger.error(f"Complete extraction error: {e}")
        return None

async def scan_assets_with_payouts(page: Page) -> dict:
    """Scan all available assets and their payouts."""
    try:
        script = """
        () => {
            const assets = {};
            const text = document.body.innerText;
            
            // Common forex/OTC pairs
            const assetPatterns = [
                "EUR/USD", "GBP/USD", "USD/JPY", "AUD/USD",
                "USD/BDT (OTC)", "USD/BRL (OTC)", "NZD/CAD (OTC)",
                "USD/PHP (OTC)", "USD/IDR (OTC)"
            ];
            
            for (const asset of assetPatterns) {
                const assetRegex = new RegExp(asset.replace(/[()]/g, '\\\\$&'), 'i');
                if (assetRegex.test(text)) {
                    // Find nearby percentage
                    const lines = text.split('\\n');
                    for (const line of lines) {
                        if (assetRegex.test(line)) {
                            const percentMatch = line.match(/([0-9]{1,3})%/);
                            if (percentMatch) {
                                assets[asset] = parseInt(percentMatch[1]);
                                break;
                            }
                        }
                    }
                }
            }
            
            return assets;
        }
        """
        result = await page.evaluate(script)
        return result or {}
    except Exception as e:
        logger.error(f"Error scanning assets: {e}")
        return {}

async def main():
    """Run the complete test."""
    logger.info("\n🎯 DOM PRICE EXTRACTION TEST SUITE")
    logger.info("=" * 80)
    logger.info("Make sure:")
    logger.info("  1. Chrome is running with: chrome.exe --remote-debugging-port=9222")
    logger.info("  2. Quotex is loaded in Chrome")
    logger.info("  3. Browser is fully loaded with price chart visible")
    logger.info("=" * 80 + "\n")
    
    # Wait for user to ensure browser is ready
    await asyncio.sleep(2)
    
    success = await test_price_extraction_comprehensive()
    
    if success:
        logger.info("\n✅ ALL TESTS PASSED - DOM price extraction is working!")
    else:
        logger.info("\n❌ TESTS FAILED - Check logs for details")
    
    logger.info("\n" + "=" * 80)

if __name__ == "__main__":
    asyncio.run(main())