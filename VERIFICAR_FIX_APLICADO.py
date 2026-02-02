"""
Script para verificar que los fixes se aplicaron correctamente
"""

import os

print("\n" + "="*80)
print("VERIFICANDO FIXES APLICADOS")
print("="*80 + "\n")

# 1. Verificar trade_executor_auto_mode.py
print("[1/3] Verificando trade_executor_auto_mode.py...")
try:
    with open('trade_executor_auto_mode.py', 'r', encoding='utf-8') as f:
        content = f.read()
    
    if 'quotex_text = "ARRIBA"' in content:
        print("  [OK] Encontrado mapeo CALL -> ARRIBA")
    else:
        print("  [ERROR] NO encontrado mapeo CALL -> ARRIBA")
    
    if 'else "ABAJO"' in content or 'ABAJO' in content:
        print("  [OK] Encontrado mapeo PUT -> ABAJO")
    else:
        print("  [ERROR] NO encontrado mapeo PUT -> ABAJO")
    
    if '"arriba"' in content.lower() and '"abajo"' in content.lower():
        print("  [OK] Encontrados selectores para 'arriba' y 'abajo'")
    else:
        print("  [ERROR] NO encontrados selectores para 'arriba'/'abajo'")
    
except Exception as e:
    print(f"  [ERROR] {e}")

# 2. Verificar broker_capture.py
print("\n[2/3] Verificando broker_capture.py...")
try:
    with open('broker_capture.py', 'r', encoding='utf-8') as f:
        content = f.read()
    
    if 'quotex_text = "ARRIBA"' in content:
        print("  [OK] Encontrado mapeo CALL -> ARRIBA")
    else:
        print("  [ERROR] NO encontrado mapeo CALL -> ARRIBA")
    
    if 'else "ABAJO"' in content or 'ABAJO' in content:
        print("  [OK] Encontrado mapeo PUT -> ABAJO")
    else:
        print("  [ERROR] NO encontrado mapeo PUT -> ABAJO")
    
    if 'js_click_script' in content and 'page.evaluate' in content:
        print("  [OK] Encontrado uso de JavaScript con page.evaluate()")
    else:
        print("  [ERROR] NO encontrado JavaScript execution")
    
except Exception as e:
    print(f"  [ERROR] {e}")

# 3. Verificar config.json
print("\n[3/3] Verificando config.json...")
try:
    import json
    with open('config.json', 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    auto_rotation = config.get('auto_asset_rotation', True)
    if auto_rotation == False:
        print(f"  [OK] auto_asset_rotation = False (correcto)")
    else:
        print(f"  [ADVERTENCIA] auto_asset_rotation = {auto_rotation}")
    
except Exception as e:
    print(f"  [ERROR] {e}")

print("\n" + "="*80)
print("RESUMEN")
print("="*80)
print("""
Si todos los checkpoints muestran [OK], los fixes estan aplicados correctamente.

PROXIMO PASO: Reinicia el bot
  python main.py

BUSCA EN LOS LOGS:
  [AUTO-TRADE] OK Clicked CALL/PUT button (Method: text match: ARRIBA/ABAJO)

Si ves ese mensaje, las trades se ejecutaran correctamente!
""")
print("="*80 + "\n")
