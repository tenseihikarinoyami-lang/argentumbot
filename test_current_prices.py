"""
Test script to capture and display current prices from WebSocket
"""
import asyncio
import sys
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

async def test_price_capture():
    """Test capturing prices from running WebSocket"""
    try:
        logger.info("\n" + "="*80)
        logger.info("🔍 TESTING PRICE CAPTURE FROM WEBSOCKET")
        logger.info("="*80 + "\n")
        
        from broker_capture import BrokerCapture
        from market_data_service import MarketDataService
        from data_interceptor import WebSocketInterceptor
        import time
        
        # Initialize
        logger.info("[1] Initializing broker...")
        broker = BrokerCapture(broker='quotex')
        await broker._start_async(headless=False)
        logger.info("[OK] Broker started\n")
        
        # Initialize market data
        logger.info("[2] Initializing market data service...")
        mds = MarketDataService()
        if broker.page:
            await mds.initialize(broker.page)
        logger.info("[OK] Market data initialized\n")
        
        # Navigate to asset
        logger.info("[3] Navigating to NZD/CAD (OTC)...")
        try:
            await broker.navigate_to_asset('NZD/CAD (OTC)')
            logger.info("[OK] Navigated to NZD/CAD (OTC)\n")
        except:
            logger.warning("[WARN] Navigation to NZD/CAD failed, continuing anyway\n")
        
        # Capture for 15 seconds
        logger.info("[4] Listening for WebSocket frames (15 seconds)...\n")
        start_time = time.time()
        last_report = start_time
        
        while time.time() - start_time < 15:
            await asyncio.sleep(0.5)
            
            # Report every 5 seconds
            if time.time() - last_report >= 5:
                logger.info(f"\n⏱️  [TIME] {int(time.time() - start_time)} seconds elapsed\n")
                
                # Check WebSocket listener
                ws_listener = mds.ws_listener
                if ws_listener:
                    logger.info(f"   📡 [WS-FRAMES] Total frames: {ws_listener.message_count}")
                    logger.info(f"   📊 [WS-TYPES] Frame types: {ws_listener.frame_types}")
                    logger.info(f"   💾 [WS-QUOTES] Quotes cache: {dict(ws_listener.quotes_cache)}")
                    logger.info(f"   📈 [WS-CANDLES] Assets with candles: {list(ws_listener.candles_cache.keys())}")
                    
                    for asset, candles in ws_listener.candles_cache.items():
                        if candles:
                            latest = candles[-1]
                            logger.info(f"      ✅ {asset}: Latest close={latest.get('close')}, Total={len(candles)}")
                    
                    if ws_listener.debug_events:
                        logger.info(f"   📋 [EVENTS] Latest: {ws_listener.debug_events[-3:]}\n")
                
                last_report = time.time()
        
        # Final report
        logger.info("\n" + "="*80)
        logger.info("📊 FINAL REPORT")
        logger.info("="*80 + "\n")
        
        ws_listener = mds.ws_listener
        logger.info(f"Total frames captured: {ws_listener.message_count}")
        logger.info(f"Frame types: {ws_listener.frame_types}")
        logger.info(f"\n💰 PRICES CAPTURED:")
        logger.info(f"Quotes cache: {dict(ws_listener.quotes_cache)}")
        
        logger.info(f"\n📈 CANDLES DATA:")
        for asset, candles in ws_listener.candles_cache.items():
            if candles:
                logger.info(f"\n   {asset}:")
                logger.info(f"   - Total candles: {len(candles)}")
                logger.info(f"   - Prices: {[c['close'] for c in candles[-5:]]}")
                logger.info(f"   - Latest: open={candles[-1]['open']}, high={candles[-1]['high']}, low={candles[-1]['low']}, close={candles[-1]['close']}")
        
        if not ws_listener.candles_cache:
            logger.warning("\n❌ NO CANDLES CAPTURED!")
            logger.info("\n📋 Debug events:")
            for event in ws_listener.debug_events[-20:]:
                logger.info(f"   {event}")
        
        logger.info("\n" + "="*80)
        
        # Clean up
        logger.info("\n[5] Closing...")
        try:
            await broker._async_close()
        except:
            pass
        
        logger.info("[OK] Test complete")
        
    except Exception as e:
        logger.error(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    asyncio.run(test_price_capture())