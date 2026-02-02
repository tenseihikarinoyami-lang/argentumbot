"""
Start bot and monitor real data extraction
"""
import sys
import time
import json
import logging
from datetime import datetime

sys.path.insert(0, r'c:\Users\usuario\Documents\2')

from main import TradingBot
from logger_config import setup_logger

logger = setup_logger(__name__)

def main():
    """Start the trading bot with monitoring"""
    
    print("\n" + "="*80)
    print("[BOT-MONITOR] INICIANDO BOT CON MONITOREO DE DATOS REALES")
    print("="*80 + "\n")
    
    logger.info("[MONITOR] Cargando configuración...")
    
    try:
        # Initialize bot
        bot = TradingBot('config.json')
        logger.info("[MONITOR] ✅ Bot inicializado")
        
        # Start bot
        logger.info("[MONITOR] Iniciando bot...")
        logger.info("[MONITOR] 🚀 Chrome se abrirá automáticamente en puerto 9222")
        logger.info("[MONITOR] 🔍 Bot buscará activos con payout >80%")
        logger.info("[MONITOR] 📊 Extracting datos REALES del gráfico")
        logger.info("[MONITOR] 📸 Screenshots se enviarán a Telegram con señales")
        
        print("\n" + "="*80)
        
        bot.start()
        
        logger.info("\n[MONITOR] Bot iniciado correctamente")
        logger.info("[MONITOR] Esperando señales...")
        
        # Keep running
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("\n[MONITOR] Bot detenido por usuario")
    
    except Exception as e:
        logger.error(f"[MONITOR] Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()