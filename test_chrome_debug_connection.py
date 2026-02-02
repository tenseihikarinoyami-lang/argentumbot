"""
Simple test to check Chrome debugging connection
"""
import asyncio
import socket
import sys
from logger_config import setup_logger

logger = setup_logger(__name__)

async def test_connection():
    """Test connection to Chrome debugging port."""
    logger.info("\n" + "="*80)
    logger.info("[TEST] Checking Chrome Debug Port Connection")
    logger.info("="*80)
    
    # Check if port 9222 is open
    logger.info("\n[1] Checking if port 9222 is open...")
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    result = sock.connect_ex(('127.0.0.1', 9222))
    sock.close()
    
    if result == 0:
        logger.info("   ✅ Port 9222 is OPEN - Chrome is listening")
    else:
        logger.error("   ❌ Port 9222 is CLOSED - Chrome not responding on debugging port")
        logger.info("\n[SOLUTION] Chrome needs to be launched with:")
        logger.info('   chrome.exe --remote-debugging-port=9222 "https://qxbroker.com/es/demo-trade"')
        return False
    
    # Try connecting with Playwright
    logger.info("\n[2] Attempting Playwright connection...")
    try:
        from playwright.async_api import async_playwright
        async with async_playwright() as pw:
            logger.info("   Connecting to Chrome over CDP...")
            browser = await pw.chromium.connect_over_cdp('http://127.0.0.1:9222')
            logger.info("   ✅ Successfully connected to Chrome")
            
            # List pages
            context = browser.contexts[0]
            logger.info(f"\n[3] Found {len(context.pages)} pages:")
            for i, page in enumerate(context.pages):
                url = page.url
                title = await page.title()
                logger.info(f"   [{i+1}] {title} - {url}")
            
            # Find Quotex page
            quotex_page = None
            for page in context.pages:
                if 'quotex' in page.url.lower() or 'qxbroker' in page.url.lower():
                    quotex_page = page
                    break
            
            if quotex_page:
                logger.info(f"\n[4] ✅ Quotex page found!")
                logger.info(f"   URL: {quotex_page.url}")
                await quotex_page.bring_to_front()
                await asyncio.sleep(2)
                
                # Try to get current price
                logger.info("\n[5] Attempting to extract price from DOM...")
                price_script = """
                    () => {
                        // Try multiple strategies
                        const strategies = [];
                        
                        // Strategy 1: Look for visible price text
                        const allText = document.body.innerText;
                        const priceMatch = allText.match(/\\b([0-9]{1,6}\\.[0-9]{3,6})\\b/);
                        if (priceMatch) {
                            strategies.push({
                                strategy: 'Text Pattern',
                                price: parseFloat(priceMatch[1])
                            });
                        }
                        
                        // Strategy 2: Look in data attributes
                        const elements = document.querySelectorAll('[data-price], [data-value], [class*="price"]');
                        for (const el of elements) {
                            const text = el.textContent.trim();
                            const num = parseFloat(text);
                            if (!isNaN(num) && num > 0.001 && num < 10000) {
                                strategies.push({
                                    strategy: 'Element Search',
                                    price: num,
                                    element: el.className || el.id || el.tagName
                                });
                                break;
                            }
                        }
                        
                        // Strategy 3: Look in SVG elements
                        const svgTexts = document.querySelectorAll('svg text, svg tspan');
                        for (const el of svgTexts) {
                            const text = el.textContent.trim();
                            const num = parseFloat(text);
                            if (!isNaN(num) && num > 0.001 && num < 10000 && text.includes('.')) {
                                strategies.push({
                                    strategy: 'SVG Search',
                                    price: num
                                });
                                break;
                            }
                        }
                        
                        return strategies;
                    }
                """
                
                results = await quotex_page.evaluate(price_script)
                logger.info(f"   Price extraction results: {results}")
                
                if results:
                    logger.info(f"   ✅ Found prices!")
                else:
                    logger.warning("   ⚠️ No prices found in DOM")
            else:
                logger.warning("   ⚠️ Quotex page not found, but other pages exist")
            
            await browser.close()
            return True
            
    except Exception as e:
        logger.error(f"   ❌ Connection failed: {e}")
        return False

if __name__ == "__main__":
    result = asyncio.run(test_connection())
    sys.exit(0 if result else 1)