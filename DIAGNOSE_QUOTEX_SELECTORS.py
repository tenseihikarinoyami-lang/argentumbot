"""
Diagnostic script to find correct CSS selectors in Quotex
Run this to inspect the current page and get correct selectors
"""

import asyncio
from playwright.async_api import async_playwright
import json

async def diagnose_quotex():
    """
    Connect to Quotex and extract all selectors for:
    1. Current asset name display
    2. Asset selector button
    3. Asset search input
    4. Asset results
    """
    async with async_playwright() as p:
        browser = await p.chromium.connect_over_cdp('http://localhost:9222')
        context = browser.contexts[0]
        
        # Find Quotex page
        page = None
        for p_temp in context.pages:
            if 'quotex' in p_temp.url.lower():
                page = p_temp
                break
        
        if not page:
            print("ERROR: Quotex page not found!")
            return
        
        print("\n" + "="*70)
        print("DIAGNOSTICANDO QUOTEX - EXTRAYENDO SELECTORES")
        print("="*70 + "\n")
        
        # ===== 1. CURRENT ASSET NAME =====
        print("\n📍 [1/5] BUSCANDO NOMBRE DEL ACTIVO ACTUAL")
        print("-" * 70)
        
        current_asset_script = """
        () => {
            const results = {};
            
            // Intentar todos los posibles selectores
            const selectors = [
                '.section-deal__name',
                '.asset-select-button__symbol',
                'div.current-asset-name',
                '[data-testid="asset-select-button-symbol"]',
                'div[class*="asset-select-button"] > div:first-child',
                'button[class*="asset-select"] > span',
                '.pair-name-holder .pair-name',
                '[class*="pair-name"]',
                '[class*="asset"]',
                'span[class*="symbol"]',
                'button[class*="section-deal"]',
                'div[class*="section-header"]',
            ];
            
            for (const selector of selectors) {
                const el = document.querySelector(selector);
                if (el && el.innerText && el.innerText.trim().length > 0) {
                    results[selector] = {
                        text: el.innerText.trim(),
                        visible: el.offsetParent !== null,
                        classes: el.className
                    };
                }
            }
            
            // También buscar por XPath patterns
            const allElements = document.querySelectorAll('*');
            for (const el of allElements) {
                const text = el.innerText?.trim() || '';
                // Buscar elementos que contienen patrones de activos (EUR/USD, GBP/USD, etc)
                if (text.match(/^[A-Z]{3}\/[A-Z]{3}/)) {
                    const path = [];
                    let current = el;
                    while (current.parentElement) {
                        path.unshift(current.tagName.toLowerCase() + (current.className ? '.' + current.className.split(' ')[0] : ''));
                        current = current.parentElement;
                    }
                    results['found_asset_pattern_' + Object.keys(results).length] = {
                        text: text,
                        tag: el.tagName,
                        classes: el.className,
                        visible: el.offsetParent !== null
                    };
                }
            }
            
            return results;
        }
        """
        
        asset_results = await page.evaluate(current_asset_script)
        for selector, data in asset_results.items():
            print(f"✓ {selector}")
            print(f"  Text: {data['text']}")
            print(f"  Classes: {data['classes']}")
            print(f"  Visible: {data['visible']}\n")
        
        # ===== 2. ASSET SELECTOR BUTTON =====
        print("\n🔘 [2/5] BUSCANDO BOTÓN DE SELECTOR DE ACTIVOS")
        print("-" * 70)
        
        button_script = """
        () => {
            const results = {};
            
            const buttonSelectors = [
                'button[class*="asset-select"]',
                'button[class*="section-deal"]',
                '[class*="asset-select-button"]',
                'button[class*="pair"]',
                'div[class*="asset-select"]',
                'button[onclick*="asset"]',
                '[role="button"][class*="asset"]',
            ];
            
            for (const selector of buttonSelectors) {
                const el = document.querySelector(selector);
                if (el) {
                    results[selector] = {
                        text: el.innerText?.trim() || 'N/A',
                        tag: el.tagName,
                        classes: el.className,
                        visible: el.offsetParent !== null,
                        clickable: el.offsetParent !== null
                    };
                }
            }
            
            return results;
        }
        """
        
        button_results = await page.evaluate(button_script)
        for selector, data in button_results.items():
            print(f"✓ {selector}")
            print(f"  Classes: {data['classes']}")
            print(f"  Visible: {data['visible']}")
            print(f"  Clickable: {data['clickable']}\n")
        
        # ===== 3. SEARCH INPUT =====
        print("\n🔍 [3/5] BUSCANDO CAMPO DE BÚSQUEDA")
        print("-" * 70)
        
        search_script = """
        () => {
            const results = {};
            
            const searchSelectors = [
                'input[class*="search"]',
                'input[type="text"]',
                'input[placeholder*="search"]',
                'input[placeholder*="Buscar"]',
                '[class*="search-input"]',
                'input[id*="search"]',
                '[class*="asset-search"]',
            ];
            
            for (const selector of searchSelectors) {
                const el = document.querySelector(selector);
                if (el) {
                    results[selector] = {
                        type: el.type,
                        placeholder: el.placeholder,
                        classes: el.className,
                        visible: el.offsetParent !== null,
                        value: el.value
                    };
                }
            }
            
            return results;
        }
        """
        
        search_results = await page.evaluate(search_script)
        for selector, data in search_results.items():
            print(f"✓ {selector}")
            print(f"  Placeholder: {data['placeholder']}")
            print(f"  Classes: {data['classes']}")
            print(f"  Visible: {data['visible']}\n")
        
        # ===== 4. ASSET DROPDOWN MENU =====
        print("\n📋 [4/5] BUSCANDO MENU DE ACTIVOS")
        print("-" * 70)
        
        dropdown_script = """
        () => {
            const results = {};
            
            const dropdownSelectors = [
                '[class*="dropdown"]',
                '[class*="modal"]',
                '[class*="popup"]',
                '[class*="list"]',
                '[class*="menu"]',
                'div[role="listbox"]',
                'div[role="dialog"]',
            ];
            
            for (const selector of dropdownSelectors) {
                const els = document.querySelectorAll(selector);
                for (const el of els) {
                    if (el.offsetParent !== null && el.innerText && el.innerText.includes('/')) {
                        results[selector + '_' + Array.from(document.querySelectorAll(selector)).indexOf(el)] = {
                            text: el.innerText.substring(0, 100),
                            classes: el.className,
                            visible: el.offsetParent !== null
                        };
                    }
                }
            }
            
            return results;
        }
        """
        
        dropdown_results = await page.evaluate(dropdown_script)
        for selector, data in dropdown_results.items():
            print(f"✓ {selector}")
            print(f"  Text preview: {data['text'][:80]}...")
            print(f"  Classes: {data['classes']}\n")
        
        # ===== 5. COMPLETE DOM STRUCTURE =====
        print("\n🗂️  [5/5] ESTRUCTURA DOM RELEVANTE")
        print("-" * 70)
        
        dom_script = """
        () => {
            const structure = {};
            
            // Buscar elementos con "deal", "asset", "pair" en el nombre de clase
            const relevantElements = Array.from(document.querySelectorAll('[class*="deal"], [class*="asset"], [class*="pair"], [class*="section"]'));
            
            structure.top_level_classes = {};
            for (const el of relevantElements.slice(0, 20)) {
                if (el.offsetParent !== null) {
                    structure.top_level_classes[el.className.split(' ')[0]] = {
                        tag: el.tagName,
                        text: el.innerText?.substring(0, 50) || '',
                        classes: el.className
                    };
                }
            }
            
            return structure;
        }
        """
        
        dom_results = await page.evaluate(dom_script)
        print("\nClases relevantes encontradas:")
        for className, data in (dom_results.get('top_level_classes', {}).items()):
            print(f"  • {className}")
            print(f"    Tag: {data['tag']}, Classes: {data['classes'][:80]}\n")
        
        print("\n" + "="*70)
        print("DIAGNÓSTICO COMPLETADO")
        print("="*70)
        print("\n💡 RECOMENDACIONES:")
        print("   1. Copia los selectores que funcionan en el diagnostico")
        print("   2. Actualiza las listas de selectores en broker_capture.py")
        print("   3. Prueba el bot de nuevo\n")
        
        await browser.close()

if __name__ == "__main__":
    try:
        asyncio.run(diagnose_quotex())
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("\n💡 Solución:")
        print("   1. Abre Quotex en Chrome con: chrome.exe --remote-debugging-port=9222")
        print("   2. Navega a https://qxbroker.com")
        print("   3. Espera a que cargue completamente")
        print("   4. Ejecuta este script nuevamente\n")
