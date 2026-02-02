#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🤖 SCRIPT PARA INICIAR EL BOT CON EXTRACCIÓN DE DATOS REALES
========================================================
Este script inicia el trading bot con:
✅ Chrome en puerto 9222
✅ Auto-descubrimiento de activos >80% payout
✅ Extracción de datos REALES del gráfico
✅ Expansión de precios a candles realistas
✅ Envío de Telegram con screenshots
"""

import asyncio
import sys
import os
import io
import time
import logging
from datetime import datetime

# Ensure UTF-8 output
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def print_header():
    """Imprime el encabezado del bot."""
    print("\n" + "=" * 80)
    print("🤖 TRADING BOT - EXTRACCIÓN DE DATOS REALES DEL GRÁFICO")
    print("=" * 80)
    print("")
    print("✅ Características activas:")
    print("   • Chrome en puerto 9222 (remote debugging)")
    print("   • Auto-descubrimiento de activos con payout >80%")
    print("   • Extracción de datos REALES del DOM de Quotex")
    print("   • Expansión de precios a candles realistas (50 candles)")
    print("   • Cálculo de indicadores técnicos basados en datos reales")
    print("   • Envío de señales con screenshots en Telegram")
    print("   • Modo anti-bot HABILITADO")
    print("")
    print("=" * 80)
    print("")

def check_chrome_connection():
    """Verifica que Chrome esté conectado en puerto 9222."""
    try:
        import socket
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        result = sock.connect_ex(('127.0.0.1', 9222))
        sock.close()
        
        if result == 0:
            logger.info("✅ Chrome está conectado en puerto 9222")
            return True
        else:
            logger.error("❌ Chrome NO está conectado en puerto 9222")
            logger.error("")
            logger.error("Para conectar Chrome, ejecuta:")
            logger.error('  "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe" --remote-debugging-port=9222 https://qxbroker.com/es/demo-tradeX')
            logger.error("")
            return False
    except Exception as e:
        logger.error(f"❌ Error verificando Chrome: {e}")
        return False

async def run_bot():
    """Ejecuta el trading bot."""
    try:
        from main import TradingBot
        
        logger.info("")
        logger.info("=" * 80)
        logger.info("🚀 INICIANDO TRADING BOT")
        logger.info("=" * 80)
        logger.info("")
        
        # Cargar configuración
        logger.info("📄 Cargando configuración...")
        bot = TradingBot(config_path='config.json')
        
        # Iniciar bot
        logger.info("🔄 Iniciando componentes...")
        bot.start()
        
        # Mantener bot corriendo
        logger.info("")
        logger.info("=" * 80)
        logger.info("✅ BOT EN EJECUCIÓN")
        logger.info("=" * 80)
        logger.info("")
        logger.info("El bot está buscando activos con payout >80% y generando señales")
        logger.info("en tiempo real basadas en datos REALES del gráfico de Quotex.")
        logger.info("")
        logger.info("Las señales se enviarán a Telegram con capturas del gráfico.")
        logger.info("")
        logger.info("Presiona Ctrl+C para detener el bot...")
        logger.info("")
        
        try:
            while True:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            logger.info("")
            logger.info("🛑 Bot detenido por usuario")
            return 0
    
    except Exception as e:
        logger.error(f"❌ Error iniciando bot: {e}")
        import traceback
        traceback.print_exc()
        return 1

async def main():
    """Función principal."""
    print_header()
    
    # Verificar Chrome
    if not check_chrome_connection():
        logger.error("")
        logger.error("⚠️  Bot no puede iniciarse sin Chrome conectado")
        return 1
    
    # Ejecutar bot
    return await run_bot()

if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        logger.info("\n🛑 Bot terminado")
        sys.exit(0)
    except Exception as e:
        logger.error(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)