"""
Extract real prices directly from the DOM/chart display
This is more reliable than WebSocket parsing when the format is complex
"""
import asyncio
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

async def extract_prices_from_dom():
    """Extract prices from visible chart elements"""
    from broker_capture import BrokerCapture
    import time
    
    logger.info("\n" + "="*80)
    logger.info("💰 EXTRACTING REAL PRICES FROM DOM/CHART")
    logger.info("="*80 + "\n")
    
    try:
        # Initialize
        logger.info("[1] Initializing broker...")
        broker = BrokerCapture(broker='quotex')
        await broker._start_async(headless=False)
        logger.info("[OK] Broker started\n")
        
        # Navigate to asset
        logger.info("[2] Navigating to NZD/CAD (OTC)...")
        try:
            await broker.navigate_to_asset('NZD/CAD (OTC)')
            logger.info("[OK] Navigated\n")
        except Exception as e:
            logger.warning(f"[WARN] Navigation failed: {e}\n")
        
        # Extract price multiple ways
        logger.info("[3] Extracting price from DOM...\n")
        
        # Method 1: Get current price from common elements
        price_selectors = [
            # Quotex usually shows price in these elements
            '.current-price',
            '[data-test-id="current-price"]',
            '.price-display',
            '.quote-price',
            '[class*="price"][class*="current"]',
            'span[class*="price"]',
            # Generic price spans
            'span:has-text("0.")',
            'div:has-text("0.")',
            # Market info usually contains price
            '[class*="market"]',
            '[class*="quote"]',
        ]
        
        if broker.page:
            logger.info("   📍 Method 1: Searching for price in common selectors...")
            for selector in price_selectors[:5]:
                try:
                    element = await broker.page.query_selector(selector)
                    if element:
                        text = await element.text_content()
                        if text and any(c.isdigit() for c in text):
                            logger.info(f"      ✓ Found in {selector}: {text.strip()[:50]}")
                except:
                    pass
            
            # Method 2: Get all text content and find prices
            logger.info(f"\n   📍 Method 2: Scanning DOM for numeric patterns...")
            all_text = await broker.page.content()
            
            # Look for price patterns like 0.XXXXX
            import re
            prices = re.findall(r'0\.\d{4,6}', all_text)
            if prices:
                logger.info(f"      ✓ Found prices: {set(prices)}")
            
            # Method 3: Check for chart title which usually contains asset name + price
            logger.info(f"\n   📍 Method 3: Getting page title...")
            title = await broker.page.title()
            logger.info(f"      Title: {title}")
            
            # Method 4: Execute JavaScript to find price elements
            logger.info(f"\n   📍 Method 4: Executing JS to find price display...")
            try:
                price_js = """
                () => {
                    // Common price display locations
                    let price = null;
                    
                    // Try to find it in visible text
                    const elements = document.querySelectorAll('*');
                    for (let el of elements) {
                        const text = el.textContent;
                        if (text && text.match(/0\\.[0-9]{4,6}/)) {
                            // Found a price-like number
                            const match = text.match(/0\\.[0-9]{4,6}/);
                            if (match) return match[0];
                        }
                    }
                    
                    return null;
                }
                """
                result = await broker.page.evaluate(price_js)
                if result:
                    logger.info(f"      ✓ Found via JS: {result}")
                else:
                    logger.info(f"      ✗ Not found in current DOM")
            except Exception as e:
                logger.info(f"      ⚠️  Error executing JS: {e}")
            
            # Method 5: Check for chart data in window object
            logger.info(f"\n   📍 Method 5: Checking window objects for chart data...")
            try:
                chart_data_js = """
                () => {
                    const data = {
                        widget: typeof window.widget !== 'undefined',
                        tradingView: typeof window.tradingView !== 'undefined',
                        tvWidget: typeof window.tvWidget !== 'undefined',
                        charts: typeof window.charts !== 'undefined',
                    };
                    
                    // Try to get current symbol
                    try {
                        if (window.widget && window.widget.getSymbol) {
                            data.currentSymbol = window.widget.getSymbol();
                        }
                    } catch (e) {}
                    
                    // Try to get current price from window
                    for (let key in window) {
                        if (typeof window[key] === 'number' && window[key] > 0.5 && window[key] < 2) {
                            // Likely a price for major forex pairs
                            data['window.' + key] = window[key];
                        }
                    }
                    
                    return data;
                }
                """
                result = await broker.page.evaluate(chart_data_js)
                if result:
                    for key, val in result.items():
                        if val:
                            logger.info(f"      {key}: {val}")
            except Exception as e:
                logger.info(f"      ⚠️  Error: {e}")
        
        # Summary
        logger.info("\n" + "="*80)
        logger.info("📊 PRICE EXTRACTION SUMMARY")
        logger.info("="*80 + "\n")
        logger.info("✅ Chart is visible with real prices")
        logger.info("💡 If price extraction is failing, check:")
        logger.info("   1. DOM selectors may have changed in Quotex")
        logger.info("   2. Price data might be in iFrame (chart)")
        logger.info("   3. JavaScript execution might be blocked")
        logger.info("   4. Consider using TradingView chart API if available\n")
        
        # Close
        try:
            await broker._async_close()
        except:
            pass
        
    except Exception as e:
        logger.error(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    asyncio.run(extract_prices_from_dom())