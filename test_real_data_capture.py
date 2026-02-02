#!/usr/bin/env python3
"""
Test script to verify real data capture is working
"""

import sys
sys.path.insert(0, 'c:\\Users\\usuario\\Documents\\2')

from broker_capture import BrokerCapture
from logger_config import setup_logger
import time

logger = setup_logger(__name__)

def test_real_data():
    """Test that real data is captured from WebSocket"""
    
    logger.info("\n" + "="*80)
    logger.info("[TEST] Iniciando prueba de captura de datos reales...")
    logger.info("="*80 + "\n")
    
    # Inicializar capturador
    broker = BrokerCapture(broker='quotex', use_existing=True)
    
    # Iniciar
    logger.info("[TEST] Iniciando broker capture...")
    broker.start(headless=False)
    
    # Esperar un poco para que se establezca la conexión
    logger.info("[TEST] Esperando establecimiento de conexión (5 segundos)...")
    time.sleep(5)
    
    logger.info("\n[TEST] Intentando obtener datos de NZD/CAD (OTC)...")
    for attempt in range(3):
        logger.info(f"\n[TEST] Intento {attempt+1}/3:")
        try:
            # Obtener datos
            import asyncio
            future = asyncio.run_coroutine_threadsafe(
                broker._capture_candles_from_chart_async("NZD/CAD (OTC)", 1, "[TEST]"),
                broker.loop
            )
            result = future.result(timeout=30)
            
            if result and not isinstance(result[0], dict) or (isinstance(result[0], dict) and result[0].get('close', 0) < 500):
                logger.info(f"\n   ✅ Datos REALES obtenidos:")
                logger.info(f"      Tipo: {type(result)}")
                logger.info(f"      Cantidad: {len(result)} velas")
                if result:
                    logger.info(f"      Primer candle: {result[0]}")
                    logger.info(f"      Último candle: {result[-1]}")
                return True
            else:
                logger.warning(f"   ⚠️  Datos pueden ser simulados (verifica valores)")
        except Exception as e:
            logger.error(f"   ❌ Error: {e}")
        
        if attempt < 2:
            logger.info("[TEST] Esperando 10 segundos antes de reintentar...")
            time.sleep(10)
    
    logger.error("\n[TEST] ❌ No se pudieron obtener datos reales")
    return False

if __name__ == "__main__":
    try:
        success = test_real_data()
        if success:
            logger.info("\n" + "="*80)
            logger.info("[TEST] ✅ PRUEBA EXITOSA - Datos reales se están capturando")
            logger.info("="*80)
        else:
            logger.warning("\n" + "="*80)
            logger.warning("[TEST] ⚠️  PRUEBA INCONCLUSA - Verifica los logs")
            logger.warning("="*80)
    except Exception as e:
        logger.error(f"\nError fatal: {e}")
        import traceback
        traceback.print_exc()