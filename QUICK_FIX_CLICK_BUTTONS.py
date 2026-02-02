"""
QUICK FIX: Trade Button Click Issue
Problema: trade_executor_auto_mode.py intenta hacer click en CALL/PUT pero falla

Solucion: Reemplazar el metodo _click_trade_button para usar JavaScript directo
en lugar de selectores CSS que no existen en Quotex
"""

import os

# Leer el archivo actual
with open('trade_executor_auto_mode.py', 'r', encoding='utf-8') as f:
    content = f.read()

# El nuevo metodo _click_trade_button que usa JavaScript
new_click_method = '''    def _click_trade_button(self, direction: str) -> bool:
        """
        Click CALL or PUT button using JavaScript execution.
        
        Args:
            direction: 'CALL' or 'PUT'
        
        Returns:
            True if successful, False otherwise
        """
        try:
            direction = direction.upper()
            
            # Use JavaScript to find and click the button
            js_click_script = f"""
            (function() {{
                // Buscar botones CALL/PUT por multiple metodos
                let button = null;
                let found_by = null;
                
                // Metodo 1: Buscar por texto exacto
                const allButtons = document.querySelectorAll('button');
                for (const btn of allButtons) {{
                    const text = btn.innerText?.trim().toUpperCase() || '';
                    if (text === '{direction}') {{
                        button = btn;
                        found_by = 'text match: {direction}';
                        break;
                    }}
                }}
                
                // Metodo 2: Buscar por clase o atributo
                if (!button) {{
                    const selectors = [
                        'button[class*="call"]',
                        'button[class*="put"]',
                        'button[class*="up"]',
                        'button[class*="down"]',
                        '[role="button"][class*="call"]',
                        '[role="button"][class*="put"]',
                    ];
                    
                    for (const sel of selectors) {{
                        const btns = document.querySelectorAll(sel);
                        if (btns.length > 0) {{
                            button = btns[0];
                            found_by = 'selector: ' + sel;
                            break;
                        }}
                    }}
                }}
                
                // Metodo 3: Ultimo recurso - buscar en el DOM activo
                if (!button) {{
                    const allDivs = document.querySelectorAll('div, button, [role="button"]');
                    for (const el of allDivs) {{
                        if (el.innerText?.toUpperCase().includes('{direction}')) {{
                            button = el;
                            found_by = 'partial text: {direction}';
                            break;
                        }}
                    }}
                }}
                
                if (button && button.offsetParent !== null) {{  // Visible
                    button.click();
                    return {{ success: true, method: found_by, text: button.innerText?.substring(0, 50) || 'N/A' }};
                }}
                
                return {{ success: false, method: found_by || 'not found', text: 'N/A' }};
            }})()
            """
            
            page = getattr(self.broker, 'page', None)
            if not page:
                self.logger.error(f"[AUTO-TRADE] Page object not available")
                return False
            
            # Ejecutar script en modo async si es necesario
            if asyncio.iscoroutinefunction(page.evaluate):
                # Async version
                import asyncio
                async def _eval_async():
                    try:
                        result = await page.evaluate(js_click_script)
                        if result.get('success'):
                            self.logger.info(f"[AUTO-TRADE] OK Clicked {direction} button (Method: {result['method']})")
                            return True
                        else:
                            self.logger.warning(f"[AUTO-TRADE] Could not find {direction} button (Tried: {result['method']})")
                            return False
                    except Exception as e:
                        self.logger.error(f"[AUTO-TRADE] JavaScript execution error: {e}")
                        return False
                
                # Ejecutar en el broker loop
                loop = getattr(self.broker, 'loop', None)
                if loop:
                    import concurrent.futures
                    future = asyncio.run_coroutine_threadsafe(_eval_async(), loop)
                    try:
                        return future.result(timeout=3)
                    except concurrent.futures.TimeoutError:
                        self.logger.error(f"[AUTO-TRADE] JavaScript execution timeout")
                        return False
            else:
                # Sync version
                try:
                    result = page.evaluate(js_click_script)
                    if result.get('success'):
                        self.logger.info(f"[AUTO-TRADE] OK Clicked {direction} button (Method: {result['method']})")
                        return True
                    else:
                        self.logger.warning(f"[AUTO-TRADE] Could not find {direction} button (Tried: {result['method']})")
                        return False
                except Exception as e:
                    self.logger.error(f"[AUTO-TRADE] JavaScript execution error: {e}")
                    return False
        
        except Exception as e:
            self.logger.error(f"[AUTO-TRADE] Error clicking {direction} button: {e}")
            return False
'''

# Encontrar el metodo _click_trade_button y reemplazarlo
import re

# Buscar la definicion del metodo
pattern = r'    def _click_trade_button\(self, direction: str\) -> bool:.*?(?=\n    def |\nclass |\Z)'
match = re.search(pattern, content, re.DOTALL)

if match:
    # Reemplazar solo si el pattern encontro el metodo
    new_content = content[:match.start()] + new_click_method + content[match.end():]
    
    # Guardar el archivo actualizado
    with open('trade_executor_auto_mode.py', 'w', encoding='utf-8') as f:
        f.write(new_content)
    
    print("[OK] trade_executor_auto_mode.py ha sido actualizado")
    print("[OK] El nuevo metodo usa JavaScript directo para hacer click")
    print("[INFO] Cambios:")
    print("  - Usa page.evaluate() en lugar de selectores CSS")
    print("  - Busca botones por texto, clase y atributo")
    print("  - Compatible con la interfaz actual de Quotex")
    print("\nProximo paso: Reinicia el bot\n")
else:
    print("[ERROR] No se pudo encontrar el metodo _click_trade_button")
    print("[INFO] La estructura del archivo podria haber cambiado")
    print("\nAlternativa: Actualiza manualmente trade_executor_auto_mode.py\n")
