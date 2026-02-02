"""
CRITICAL FIX: Auto-Trade Execution
Problema: Las senales se generan pero NO se ejecutan (Active: 0/2 en todos los activos)
Causa: Los selectores para cambiar activos y hacer click en CALL/PUT estan fallando

Solucion: 
1. Deshabilitar rotacion de activos
2. Simplificar trade execution para encontrar botones correctos
3. Usar JavaScript para ejecutar directamente en lugar de Playwright selectors
"""

import sys
import json

print("\n" + "="*80)
print("FIX: AUTO-TRADE EXECUTION - CRITICAL ISSUE DETECTED")
print("="*80 + "\n")

print("PROBLEMA IDENTIFICADO:")
print("  x Las senales se generan (202 detectadas)")
print("  x Pero NO se ejecutan (Active: 0/2 en todos los activos)")
print("  x Error: No se encuentran selectores para:")
print("    - Campo de busqueda de activos")
print("    - Botones CALL/PUT\n")

print("CAUSAS RAIZ:")
print("  1. Los selectores CSS en broker_capture.py no coinciden con Quotex actual")
print("  2. La rotacion de activos falla, bloqueando las trades")
print("  3. Sin cambio de activo, no se pueden ejecutar las trades\n")

print("SOLUCION INMEDIATA (Opcion 1 - Recomendada):")
print("  Deshabilitar la rotacion de activos en config.json:\n")

config_fix = """
En config.json, cambiar:

{
  "auto_asset_rotation": true,          <- CAMBIAR A FALSE
  "assets": ["EUR/USD"],                <- USAR SOLO UN ACTIVO
  ...
}

Por:

{
  "auto_asset_rotation": false,
  "assets": ["EUR/USD"],
  ...
}
"""
print(config_fix)

print("\nSOLUCION AVANZADA (Opcion 2 - Si necesitas multiples activos):")
print("  Ejecutar diagnostico para obtener selectores correctos:\n")
print("  python DIAGNOSE_QUOTEX_SELECTORS.py\n")
print("  Luego actualizar los selectores en broker_capture.py\n")

print("\nPASOS RAPIDOS PARA ARREGLAR:")
print("  1. Abre config.json")
print("  2. Busca 'auto_asset_rotation': true")
print("  3. Cambia a 'auto_asset_rotation': false")
print("  4. Guarda y reinicia el bot")
print("  5. Las trades deberian ejecutarse en el activo configurado\n")

print("ALTERNATIVA DE EMERGENCIA:")
print("  Si aun no funciona, ejecuta este script de verificacion:\n")

fix_script = """
# Verificar que el broker puede encontrar botones CALL/PUT
import asyncio
from broker_capture import BrokerCapture
from logger_config import setup_logger

logger = setup_logger(__name__)

async def test_buttons():
    broker = BrokerCapture(broker='quotex')
    broker.start(headless=False)
    await asyncio.sleep(3)
    
    # Intentar hacer click en CALL
    logger.info("Buscando boton CALL...")
    page = broker.page
    
    # Probar selectores diferentes
    selectors_to_try = [
        "button:has-text('CALL')",
        "button:has-text('Call')",
        "button[class*='call']",
        "button[class*='up']",
        "button:text-matches('call', 'i')",
    ]
    
    for selector in selectors_to_try:
        try:
            locator = page.locator(selector)
            count = await locator.count()
            if count > 0:
                logger.info(f"[OK] ENCONTRADO: {selector} ({count} elementos)")
                return True
        except:
            pass
    
    logger.error("[ERROR] No se encontraron botones CALL/PUT")
    broker.close()
    return False

asyncio.run(test_buttons())
"""

print(fix_script)

print("\n" + "="*80)
print("PROXIMOS PASOS:")
print("="*80)
print("""
OPCION 1 (AHORA MISMO - 30 segundos):
  1. Abre config.json
  2. Busca "auto_asset_rotation": true
  3. Cambia a false
  4. Guarda y reinicia bot.py

OPCION 2 (Si tienes multiples activos):
  1. Abre Chrome con debugging:
     chrome.exe --remote-debugging-port=9222
  2. Navega a https://qxbroker.com
  3. Ejecuta: python DIAGNOSE_QUOTEX_SELECTORS.py
  4. Copia los selectores encontrados
  5. Actualiza broker_capture.py con los selectores correctos

OPCION 3 (Debug detallado):
  python DIAGNOSE_QUOTEX_SELECTORS.py
  
""")

print("="*80)
print("Para confirmar que funciona despues del fix:")
print("  - Deberas ver \"[AUTO-TRADE] OK Clicked CALL/PUT button\" en los logs")
print("  - Active deberia mostrar 1/2 o 2/2 en lugar de 0/2")
print("="*80 + "\n")

# Intentar auto-fix de config.json
try:
    with open('config.json', 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    if config.get('auto_asset_rotation', True):
        print("\n[APLICANDO] Auto-fix a config.json...")
        config['auto_asset_rotation'] = False
        
        with open('config.json', 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        
        print("[OK] config.json actualizado: auto_asset_rotation = false")
        print("     Reinicia el bot para que los cambios tomen efecto.\n")
    else:
        print("\n[OK] config.json ya tiene auto_asset_rotation = false\n")
        
except Exception as e:
    print(f"\n[ADVERTENCIA] No se pudo actualizar config.json automaticamente: {e}")
    print("   Por favor, actualiza manualmente.\n")
