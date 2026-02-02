#!/usr/bin/env python3
"""
Run bot with comprehensive monitoring to verify real data capture
"""

import sys
sys.path.insert(0, 'c:\\Users\\usuario\\Documents\\2')

import json
import time
from datetime import datetime
from main import TradingBot
from logger_config import setup_logger

logger = setup_logger(__name__)

def monitor_websocket_data(bot, duration_seconds=30):
    """Monitor WebSocket data capture in real-time"""
    
    logger.info("\n" + "="*80)
    logger.info("[MONITOR] Iniciando monitoreo de datos WebSocket...")
    logger.info("="*80 + "\n")
    
    start_time = time.time()
    check_interval = 5  # Check every 5 seconds
    
    while time.time() - start_time < duration_seconds:
        try:
            # Get WebSocket listener status
            if bot.broker.market_data_service and bot.broker.market_data_service.ws_listener:
                ws_listener = bot.broker.market_data_service.ws_listener
                
                logger.info(f"\n[MONITOR] Status @ {datetime.now().strftime('%H:%M:%S')}:")
                logger.info(f"   Frames recibidos: {ws_listener.message_count}")
                logger.info(f"   Activos en cache: {list(ws_listener.candles_cache.keys())}")
                
                # Mostrar cantidad de candles por activo
                for asset, candles in ws_listener.candles_cache.items():
                    logger.info(f"      • {asset}: {len(candles)} candles")
                
                # Check if we have data for the target asset
                if 'NZD/CAD (OTC)' in ws_listener.candles_cache:
                    candles = ws_listener.candles_cache['NZD/CAD (OTC)']
                    if candles:
                        latest = candles[-1]
                        logger.info(f"\n   ✅ Último candle NZD/CAD (OTC):")
                        logger.info(f"      Price: {latest.get('close', 'N/A')}")
                        logger.info(f"      Time: {latest.get('time', 'N/A')}")
            
            time.sleep(check_interval)
            
        except Exception as e:
            logger.error(f"[MONITOR] Error: {e}")
    
    logger.info("\n" + "="*80)
    logger.info("[MONITOR] Monitoreo completado")
    logger.info("="*80)

def main():
    """Run bot with monitoring"""
    
    logger.info("\n" + "="*80)
    logger.info("[TEST] Iniciando bot con monitoreo de datos reales...")
    logger.info("="*80 + "\n")
    
    try:
        # Create bot
        bot = TradingBot('config.json')
        
        # Start bot
        logger.info("[TEST] Iniciando bot...")
        bot.start()
        
        # Monitor for 60 seconds
        logger.info("[TEST] Bot iniciado. Monitoreando por 60 segundos...")
        monitor_websocket_data(bot, duration_seconds=60)
        
        # Get final stats
        logger.info("\n[TEST] Estadísticas finales:")
        logger.info(f"   Señales generadas: {len(bot.last_signals)}")
        logger.info(f"   Activos en cache: {list(bot.broker.market_data_service.ws_listener.candles_cache.keys())}")
        
    except Exception as e:
        logger.error(f"[TEST] Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()