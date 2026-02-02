"""
Diagnose PUT button selectors in Quotex
Captures actual HTML structure to find the correct selectors
"""

import asyncio
import json
from playwright.async_api import async_playwright

async def diagnose_button_selectors():
    """Diagnose PUT and CALL button selectors by capturing actual HTML."""
    
    async with async_playwright() as p:
        # Connect to existing Chrome instance on port 9222
        browser = await p.chromium.connect_over_cdp('http://localhost:9222')
        context = browser.contexts[0]
        
        # Find Quotex page
        page = None
        for p_instance in context.pages:
            if 'quotex' in p_instance.url.lower():
                page = p_instance
                break
        
        if not page:
            print("ERROR: Quotex page not found. Make sure Quotex is open in Chrome.")
            return
        
        print("[DIAGNOSIS] Connected to Quotex page")
        print(f"[DIAGNOSIS] URL: {page.url}")
        
        # Get all buttons
        try:
            # Get all button elements
            buttons = await page.query_selector_all('button')
            print(f"\n[DIAGNOSIS] Found {len(buttons)} button elements total")
            
            # Analyze each button
            put_buttons = []
            call_buttons = []
            
            for idx, btn in enumerate(buttons):
                try:
                    # Get button text
                    text = await btn.text_content()
                    
                    # Get HTML
                    html = await btn.evaluate('el => el.outerHTML')
                    
                    # Get attributes
                    class_attr = await btn.evaluate('el => el.getAttribute("class")')
                    id_attr = await btn.evaluate('el => el.getAttribute("id")')
                    data_testid = await btn.evaluate('el => el.getAttribute("data-testid")')
                    data_action = await btn.evaluate('el => el.getAttribute("data-action")')
                    
                    if text:
                        text = text.strip()
                    
                    # Determine if PUT or CALL
                    if text and ('PUT' in text.upper() or 'DOWN' in text.upper()):
                        put_buttons.append({
                            'text': text,
                            'class': class_attr,
                            'id': id_attr,
                            'data-testid': data_testid,
                            'data-action': data_action,
                            'html_sample': html[:200]
                        })
                        print(f"\n✅ PUT Button #{len(put_buttons)}:")
                        print(f"   Text: {text}")
                        print(f"   Class: {class_attr}")
                        print(f"   ID: {id_attr}")
                        print(f"   data-testid: {data_testid}")
                        print(f"   data-action: {data_action}")
                        print(f"   HTML: {html[:300]}...")
                    
                    elif text and ('CALL' in text.upper() or 'UP' in text.upper()):
                        call_buttons.append({
                            'text': text,
                            'class': class_attr,
                            'id': id_attr,
                            'data-testid': data_testid,
                            'data-action': data_action,
                            'html_sample': html[:200]
                        })
                        print(f"\n✅ CALL Button #{len(call_buttons)}:")
                        print(f"   Text: {text}")
                        print(f"   Class: {class_attr}")
                        print(f"   ID: {id_attr}")
                        print(f"   data-testid: {data_testid}")
                        print(f"   data-action: {data_action}")
                        print(f"   HTML: {html[:300]}...")
                
                except Exception as e:
                    print(f"Error analyzing button {idx}: {e}")
            
            # Generate selectors
            print("\n" + "="*80)
            print("GENERATED SELECTORS:")
            print("="*80)
            
            put_selectors = []
            call_selectors = []
            
            if put_buttons:
                first_put = put_buttons[0]
                if first_put['class']:
                    # Extract class names that contain 'put'
                    classes = [c for c in first_put['class'].split() if 'put' in c.lower()]
                    if classes:
                        put_selectors.append(f"button[class*='{classes[0]}']")
                    put_selectors.append(f"button[class*='{first_put['class'].split()[0] if first_put['class'] else ''}']")
                
                if first_put['id']:
                    put_selectors.append(f"button#{first_put['id']}")
                
                if first_put['data-action']:
                    put_selectors.append(f"button[data-action='{first_put['data-action']}']")
                
                if first_put['data-testid']:
                    put_selectors.append(f"button[data-testid='{first_put['data-testid']}']")
            
            if call_buttons:
                first_call = call_buttons[0]
                if first_call['class']:
                    classes = [c for c in first_call['class'].split() if 'call' in c.lower()]
                    if classes:
                        call_selectors.append(f"button[class*='{classes[0]}']")
                    call_selectors.append(f"button[class*='{first_call['class'].split()[0] if first_call['class'] else ''}']")
                
                if first_call['id']:
                    call_selectors.append(f"button#{first_call['id']}")
                
                if first_call['data-action']:
                    call_selectors.append(f"button[data-action='{first_call['data-action']}']")
                
                if first_call['data-testid']:
                    call_selectors.append(f"button[data-testid='{first_call['data-testid']}']")
            
            print("\n📍 PUT SELECTORS (in priority order):")
            for i, sel in enumerate(put_selectors, 1):
                print(f"  {i}. {sel}")
            
            print("\n📍 CALL SELECTORS (in priority order):")
            for i, sel in enumerate(call_selectors, 1):
                print(f"  {i}. {sel}")
            
            # Save to file
            with open('put_call_selectors.json', 'w') as f:
                json.dump({
                    'put_buttons': put_buttons,
                    'call_buttons': call_buttons,
                    'put_selectors': put_selectors,
                    'call_selectors': call_selectors
                }, f, indent=2)
            
            print("\n✅ Selectors saved to put_call_selectors.json")
        
        except Exception as e:
            print(f"Error during diagnosis: {e}")
            import traceback
            traceback.print_exc()

if __name__ == '__main__':
    print("Starting PUT button selector diagnosis...")
    print("Make sure Quotex is open in Chrome with debugging enabled on port 9222")
    print("=" * 80)
    asyncio.run(diagnose_button_selectors())
