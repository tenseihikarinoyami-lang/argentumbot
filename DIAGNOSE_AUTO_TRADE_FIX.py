#!/usr/bin/env python3
"""
Diagnose AUTO MODE Trade Execution - Find CALL/PUT buttons in Quotex
"""

import asyncio
import time
import sys
import json
from broker_capture import BrokerCapture
from logger_config import setup_logger

logger = setup_logger(__name__)

def main():
    print("\n" + "="*60)
    print("AUTO TRADE BUTTON FINDER - Quotex Diagnosis")
    print("="*60)
    
    try:
        # Load config
        with open('config.json', 'r') as f:
            config = json.load(f)
        
        # Initialize broker
        print("\n[1/4] Initializing broker...")
        broker = BrokerCapture(broker=config['broker'])
        broker.start(headless=False)
        time.sleep(3)
        
        # Get page reference
        print("[2/4] Getting page reference...")
        page = getattr(broker, 'page', None)
        if not page:
            print("❌ ERROR: Could not get page reference")
            return
        
        # Try to find CALL button with different selectors
        print("\n[3/4] Searching for CALL/PUT buttons...")
        print("\nTrying to locate buttons...")
        
        selectors = [
            "button[class*='call'], button[class*='Call'], button[class*='CALL']",
            "button[data-action='call']",
            "button[onclick*='call']",
            "button[data-testid='call-button']",
            "button[data-direction='call']",
            "button:has-text('CALL')",
            ".call-button",
            "#call-btn",
            "button",  # All buttons
        ]
        
        for selector in selectors:
            try:
                async def find_button():
                    try:
                        locator = page.locator(selector)
                        count = await locator.count()
                        if count > 0:
                            print(f"  ✅ Found {count} element(s) with selector: {selector}")
                            # Try to get text of first element
                            if count > 0:
                                text = await locator.first.text_content()
                                if text:
                                    print(f"     Text: {text[:50]}")
                        else:
                            print(f"  ❌ No elements found with selector: {selector}")
                    except Exception as e:
                        print(f"  ⚠️  Selector error: {selector} -> {str(e)[:50]}")
                
                # Run in broker's event loop if available
                loop = getattr(broker, 'loop', None)
                if loop:
                    import concurrent.futures
                    future = asyncio.run_coroutine_threadsafe(find_button(), loop)
                    future.result(timeout=5)
                else:
                    print(f"  ⚠️  No event loop available for selector: {selector}")
                    
            except Exception as e:
                print(f"  ❌ Error: {selector} -> {e}")
        
        print("\n[4/4] HTML inspection (first 2000 chars)...")
        try:
            async def get_html():
                content = await page.content()
                # Look for button sections
                import re
                buttons = re.findall(r'<button[^>]*>.*?</button>', content, re.IGNORECASE | re.DOTALL)
                print(f"\nFound {len(buttons)} button elements in HTML:")
                for i, btn in enumerate(buttons[:5]):  # Show first 5
                    cleaned = btn[:150].replace('\n', ' ')
                    print(f"  [{i+1}] {cleaned}...")
            
            loop = getattr(broker, 'loop', None)
            if loop:
                import concurrent.futures
                future = asyncio.run_coroutine_threadsafe(get_html(), loop)
                future.result(timeout=5)
        except Exception as e:
            print(f"Could not inspect HTML: {e}")
        
        print("\n" + "="*60)
        print("Diagnosis complete. Keep browser open for inspection.")
        print("="*60)
        
        # Keep browser open
        input("\nPress Enter to close browser...")
        
    except Exception as e:
        print(f"❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        try:
            broker.close()
        except:
            pass

if __name__ == '__main__':
    main()
