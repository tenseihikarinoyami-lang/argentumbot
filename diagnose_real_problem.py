#!/usr/bin/env python3
"""
Diagnostic script to identify why real data isn't being captured
"""

import asyncio
import sys
import json
from playwright.async_api import async_playwright
from logger_config import setup_logger

logger = setup_logger(__name__)

async def diagnose():
    """Run comprehensive diagnostic"""
    
    logger.info("\n" + "="*80)
    logger.info("[DIAGNOSTIC] Starting real data capture diagnosis...")
    logger.info("="*80 + "\n")
    
    try:
        playwright = await async_playwright().start()
        
        # Try to connect to Chrome
        logger.info("[1/6] Connecting to Chrome on port 9222...")
        try:
            browser = await asyncio.wait_for(
                playwright.chromium.connect_over_cdp('http://localhost:9222'),
                timeout=5.0
            )
            logger.info("   ✅ Connected to Chrome")
        except Exception as e:
            logger.error(f"   ❌ Failed to connect: {e}")
            return
        
        # Get the first page
        context = browser.contexts[0]
        if not context.pages:
            logger.error("   ❌ No pages available")
            return
        
        page = context.pages[0]
        logger.info(f"   ✅ Got page, URL: {page.url}\n")
        
        # Diagnostic 1: Get current asset
        logger.info("[2/6] Checking current asset displayed...")
        asset_script = """
        () => {
            const selectors = [
                '.section-deal__name',
                '.asset-select-button__symbol',
                'div.current-asset-name',
                '[data-testid="asset-select-button-symbol"]',
                'div[class*="asset-select-button"] > div:first-child',
                'button[class*="asset-select"] > span',
                '.pair-name-holder .pair-name'
            ];
            
            for (const selector of selectors) {
                const el = document.querySelector(selector);
                if (el && el.innerText.trim()) {
                    return {
                        selector: selector,
                        asset: el.innerText.trim()
                    };
                }
            }
            return { error: 'Asset not found', selectors_tried: selectors.length };
        }
        """
        
        try:
            result = await page.evaluate(asset_script)
            logger.info(f"   📊 Asset script result: {json.dumps(result, indent=2)}")
        except Exception as e:
            logger.error(f"   ❌ Error getting asset: {e}")
        
        logger.info()
        
        # Diagnostic 2: Get payout
        logger.info("[3/6] Checking current payout...")
        payout_script = """
        () => {
            try {
                const tradePanel = document.querySelector('.deal-form-profit');
                if (tradePanel) {
                    const profitElement = tradePanel.querySelector('.deal-form-profit__value');
                    if (profitElement) {
                        const payoutText = profitElement.innerText.replace('%', '').trim();
                        return parseInt(payoutText);
                    }
                }
            } catch (e) {}
            return null;
        }
        """
        
        try:
            payout = await page.evaluate(payout_script)
            logger.info(f"   💰 Payout: {payout}%")
            if payout and payout >= 80:
                logger.info(f"   ✅ Payout is >= 80% - good for trading")
            else:
                logger.info(f"   ⚠️  Payout is < 80% - not suitable")
        except Exception as e:
            logger.error(f"   ❌ Error getting payout: {e}")
        
        logger.info()
        
        # Diagnostic 3: Check Network tab for WebSocket
        logger.info("[4/6] Checking WebSocket connections...")
        ws_script = """
        () => {
            return {
                connectionType: navigator.connection?.effectiveType || 'unknown',
                onLine: navigator.onLine,
                userAgent: navigator.userAgent.substring(0, 50) + '...'
            };
        }
        """
        
        try:
            net_info = await page.evaluate(ws_script)
            logger.info(f"   🌐 Network info: {json.dumps(net_info, indent=2)}")
        except Exception as e:
            logger.error(f"   ❌ Error checking network: {e}")
        
        logger.info()
        
        # Diagnostic 4: Check page memory for asset data
        logger.info("[5/6] Checking for market data in page...")
        market_data_script = """
        () => {
            const results = {
                window_keys: Object.keys(window).filter(k => 
                    k.includes('asset') || k.includes('quote') || 
                    k.includes('price') || k.includes('ticker')
                ).slice(0, 20),
                localStorage_keys: Object.keys(localStorage).filter(k =>
                    k.includes('asset') || k.includes('quote') || 
                    k.includes('price')
                ).slice(0, 10)
            };
            return results;
        }
        """
        
        try:
            data = await page.evaluate(market_data_script)
            logger.info(f"   💾 Available data keys: {json.dumps(data, indent=2)}")
        except Exception as e:
            logger.error(f"   ❌ Error checking data: {e}")
        
        logger.info()
        
        # Diagnostic 5: Try to manually navigate to an asset
        logger.info("[6/6] Testing asset navigation...")
        logger.info("   🔍 Looking for asset selector button...")
        
        asset_selectors = [
            'button[class*="asset-select"]',
            '.section-deal__name',
            '.left-sidebar-header__asset',
            'div[class*="asset-select-button"]'
        ]
        
        found_selector = None
        for selector in asset_selectors:
            try:
                element = await page.query_selector(selector)
                if element:
                    found_selector = selector
                    logger.info(f"   ✅ Found selector: {selector}")
                    break
            except:
                pass
        
        if found_selector:
            logger.info(f"   📍 Asset selector available for navigation")
        else:
            logger.info(f"   ⚠️  Could not find asset selector - navigation may not work")
        
        logger.info()
        logger.info("="*80)
        logger.info("[DIAGNOSTIC] Analysis complete")
        logger.info("="*80)
        
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(diagnose())