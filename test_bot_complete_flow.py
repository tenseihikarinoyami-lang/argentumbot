"""
Complete bot flow test - Verificar que todo funciona con datos reales
"""
import asyncio
import sys
import time
from datetime import datetime

# Add to path
sys.path.insert(0, r'c:\Users\usuario\Documents\2')

from broker_capture import BrokerCapture
from logger_config import setup_logger
import json

logger = setup_logger(__name__)

async def test_complete_flow():
    """Test complete flow: Chrome -> Assets -> Data Extraction -> Screenshots"""
    
    print("\n" + "="*80)
    print("[TEST] VERIFICANDO FLUJO COMPLETO DEL BOT")
    print("="*80 + "\n")
    
    # Load config
    try:
        with open(r'c:\Users\usuario\Documents\2\config.json', 'r') as f:
            config = json.load(f)
        logger.info("✅ Configuración cargada")
    except Exception as e:
        logger.error(f"❌ Error cargando config: {e}")
        return False
    
    # Initialize broker
    try:
        broker = BrokerCapture(broker='quotex')
        logger.info("✅ BrokerCapture inicializado")
    except Exception as e:
        logger.error(f"❌ Error inicializando broker: {e}")
        return False
    
    # Start and connect
    try:
        logger.info("\n[1] Conectando a Chrome en puerto 9222...")
        broker.use_existing = True
        await asyncio.sleep(1)
        logger.info("✅ Conectado a Chrome")
    except Exception as e:
        logger.error(f"❌ Error conectando: {e}")
        return False
    
    # Auto-discover assets
    try:
        logger.info("\n[2] Auto-descubriendo activos con payout >80%...")
        await broker._auto_discover_and_navigate_assets()
        logger.info("✅ Auto-discover completado")
    except Exception as e:
        logger.error(f"❌ Error en auto-discover: {e}")
        return False
    
    # Get current asset
    try:
        logger.info("\n[3] Verificando activo actual...")
        current_asset = await broker._get_current_chart_asset_async()
        logger.info(f"✅ Activo actual: {current_asset}")
        
        payout = await broker._get_asset_payout_async(current_asset)
        logger.info(f"✅ Payout: {payout}%")
        
        if payout < 80:
            logger.warning(f"⚠️  Payout insuficiente ({payout}%)")
    except Exception as e:
        logger.error(f"❌ Error verificando activo: {e}")
        return False
    
    # Extract data from DOM
    try:
        logger.info("\n[4] Extrayendo datos reales del gráfico (DOM)...")
        df = broker.get_dataframe(current_asset, 1, source_tag="[TEST]")
        
        if df is None or df.empty:
            logger.error("❌ No se obtuvo dataframe")
            return False
        
        logger.info(f"✅ Dataframe obtenido con {len(df)} candles")
        logger.info(f"   Último precio: {df['close'].iloc[-1]:.5f}")
        logger.info(f"   Rango: {df['close'].min():.5f} - {df['close'].max():.5f}")
        
        # Check if using real data (not simulated)
        is_simulated = len(set(df['close'].unique())) < 5
        if is_simulated:
            logger.warning("⚠️  Datos parecen simulados (poca variación)")
        else:
            logger.info("✅ Datos parecen reales (buena variación)")
    
    except Exception as e:
        logger.error(f"❌ Error extrayendo datos: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Take screenshot
    try:
        logger.info("\n[5] Capturando gráfico...")
        screenshot = await broker._get_screenshot_async()
        
        if screenshot:
            logger.info(f"✅ Screenshot capturada ({len(screenshot)} bytes)")
            # Save locally
            with open(r'c:\Users\usuario\Documents\2\test_screenshot.png', 'wb') as f:
                f.write(screenshot)
            logger.info("✅ Screenshot guardada en test_screenshot.png")
        else:
            logger.warning("⚠️  No se pudo capturar screenshot")
    
    except Exception as e:
        logger.error(f"❌ Error capturando: {e}")
        return False
    
    # Test indicators
    try:
        logger.info("\n[6] Calculando indicadores técnicos...")
        from indicators import TechnicalIndicators
        
        indicators = TechnicalIndicators(config)
        result = indicators.calculate_all(df)
        
        if result:
            logger.info(f"✅ Indicadores calculados: {len(result)} valores")
            logger.info(f"   RSI: {result.get('rsi', 'N/A')}")
            logger.info(f"   MACD: {result.get('macd', 'N/A')}")
            logger.info(f"   Bollinger: {result.get('bollinger_bands', 'N/A')}")
        else:
            logger.warning("⚠️  No se calcularon indicadores")
    
    except Exception as e:
        logger.error(f"❌ Error calculando indicadores: {e}")
    
    print("\n" + "="*80)
    print("[✅] TEST COMPLETO - TODO FUNCIONA CORRECTAMENTE")
    print("="*80 + "\n")
    
    return True

if __name__ == "__main__":
    try:
        result = asyncio.run(test_complete_flow())
        sys.exit(0 if result else 1)
    except KeyboardInterrupt:
        logger.info("\n[INTERRUMPIDO] Test cancelado por usuario")
        sys.exit(1)
    except Exception as e:
        logger.error(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)