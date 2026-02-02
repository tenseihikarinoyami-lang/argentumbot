#!/usr/bin/env python3
"""
TEST RÁPIDO: Verifica si el bot puede detectar y cambiar activos
Ejecuta esto PRIMERO antes del diagnóstico completo
"""

import asyncio
import sys
import time
from datetime import datetime

print("""
╔═════════════════════════════════════════════════════════════════╗
║  TEST RÁPIDO: Detección y Cambio de Activos en Quotex         ║
╚═════════════════════════════════════════════════════════════════╝
""")

print("\n📋 PRE-REQUISITOS:")
print("   1. Chrome debe estar abierto en http://localhost:9222")
print("   2. Quotex debe estar completamente cargado")
print("   3. Debes ver el gráfico con precios reales\n")

input("Presiona ENTER para continuar (asegúrate que Chrome está listo)...")

try:
    from broker_capture import BrokerCapture
    from logger_config import setup_logger
    
    logger = setup_logger(__name__)
    
    print("\n⏳ Conectando a Chrome en localhost:9222...")
    broker = BrokerCapture(broker='quotex', use_existing=True)
    broker.start()
    
    print("\n⏳ Esperando 5 segundos para conectar completamente...")
    time.sleep(5)
    
    print("\n" + "="*70)
    print("TEST 1: Detectar Asset Actual")
    print("="*70)
    
    try:
        current_asset = broker.get_current_chart_asset()
        if current_asset:
            print(f"✅ Asset detectado: {current_asset}")
            print(f"   Status: OK - El selector funciona")
        else:
            print(f"❌ Asset NO detectado (None)")
            print(f"   Status: FALLÓ - El selector está incorrecto")
            print(f"\n💡 ACCIÓN REQUERIDA:")
            print(f"   Ejecuta: python DIAGNOSE_QUOTEX_SELECTORS.py")
            print(f"   para encontrar los selectores correctos")
    except Exception as e:
        print(f"❌ Error detectando asset: {e}")
        print(f"   Status: ERROR CRÍTICO")
    
    print("\n" + "="*70)
    print("TEST 2: Obtener Payout del Asset Actual")
    print("="*70)
    
    try:
        if current_asset:
            payout = broker.get_asset_payout(current_asset)
            print(f"✅ Payout de {current_asset}: {payout}%")
            
            if payout >= 80:
                print(f"   Status: OK - Payout es suficiente (>=80%)")
            else:
                print(f"   Status: WARNING - Payout insuficiente (<80%)")
        else:
            print(f"⚠️  No se puede obtener payout sin asset detectado")
    except Exception as e:
        print(f"❌ Error obteniendo payout: {e}")
    
    print("\n" + "="*70)
    print("TEST 3: Cambiar a Activo Diferente (EUR/USD)")
    print("="*70)
    
    try:
        print("⏳ Intentando cambiar a EUR/USD...")
        success = broker.change_asset_on_chart("EUR/USD")
        
        if success:
            print(f"✅ Cambio iniciado exitosamente")
            
            time.sleep(5)
            new_asset = broker.get_current_chart_asset()
            
            if new_asset and 'EUR' in new_asset.upper():
                print(f"✅ Cambio confirmado: {new_asset}")
                print(f"   Status: OK - El bot puede cambiar activos")
            else:
                print(f"⚠️  Cambio iniciado pero no confirmado: {new_asset}")
                print(f"   Status: PARCIAL - Intenta manualmente en Chrome")
        else:
            print(f"❌ Cambio falló")
            print(f"   Status: FALLÓ - El selector del botón está incorrecto")
            print(f"\n💡 ACCIÓN REQUERIDA:")
            print(f"   Ejecuta: python DIAGNOSE_QUOTEX_SELECTORS.py")
            print(f"   para encontrar el botón de selección correcto")
    
    except Exception as e:
        print(f"❌ Error cambiando asset: {e}")
        print(f"   Status: ERROR CRÍTICO")
    
    print("\n" + "="*70)
    print("RESUMEN")
    print("="*70)
    
    print("""
✅ SI TODOS LOS TESTS PASARON:
   El bot debería funcionar en modo automático ahora
   Ejecuta: python main.py

❌ SI ALGÚN TEST FALLÓ:
   1. Ejecuta: python DIAGNOSE_QUOTEX_SELECTORS.py
   2. Obtén los selectores correctos
   3. Actualiza broker_capture.py con los selectores encontrados
   4. Repite este test para verificar

⚠️  SI CHROME NO RESPONDE:
   1. Abre Chrome manualmente: chrome.exe --remote-debugging-port=9222
   2. Navega a: https://qxbroker.com/es/demo-trade
   3. Espera a que cargue completamente (5-10 segundos)
   4. Ejecuta este test de nuevo

Archivo de ayuda: QUICK_FIX_AUTO_MODE.txt
Guía completa: FIX_AUTO_MODE_STEP_BY_STEP.md
    """)
    
    print("\n✅ Test completado\n")

except ImportError as e:
    print(f"\n❌ Error: No se puede importar módulos necesarios")
    print(f"   Error: {e}")
    print(f"\n💡 Solución:")
    print(f"   Asegúrate que estés en el directorio correcto:")
    print(f"   cd c:\\Users\\usuario\\Documents\\2")
    print(f"   python TEST_ASSET_DETECTION.py")

except Exception as e:
    print(f"\n❌ Error inesperado: {e}")
    import traceback
    traceback.print_exc()
    print(f"\n💡 Contacta al desarrollador con este error")
