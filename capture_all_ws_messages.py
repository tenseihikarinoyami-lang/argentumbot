"""
Capture ALL WebSocket messages to understand the exact data structure
"""
import asyncio
import logging
import json
from datetime import datetime

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

async def capture_all_messages():
    """Capture and display ALL WebSocket messages"""
    from broker_capture import BrokerCapture
    from data_interceptor import WebSocketInterceptor
    import time
    
    logger.info("\n" + "="*80)
    logger.info("🔍 CAPTURING ALL WEBSOCKET MESSAGES (NO FILTERING)")
    logger.info("="*80 + "\n")
    
    try:
        # Initialize
        logger.info("[1] Initializing broker...")
        broker = BrokerCapture(broker='quotex')
        await broker._start_async(headless=False)
        logger.info("[OK] Broker started\n")
        
        # Create custom WebSocket listener with detailed logging
        ws_listener = WebSocketInterceptor()
        frame_log = []
        
        original_on_frame = ws_listener._on_frame_received
        
        def capture_all_frames(payload):
            """Capture EVERY frame exactly as it arrives"""
            try:
                payload_str = payload.decode('utf-8', errors='ignore')
                
                # Parse JSON to see what we get
                if payload_str.startswith('42'):
                    try:
                        json_str = payload_str[2:]
                        data = json.loads(json_str)
                        frame_log.append({
                            'type': 'json_42',
                            'data': data,
                            'raw': payload_str[:100]
                        })
                    except:
                        frame_log.append({
                            'type': 'json_42_failed',
                            'raw': payload_str[:100]
                        })
                elif payload_str.startswith('\x04'):
                    frame_log.append({
                        'type': 'binary',
                        'raw': repr(payload_str[:100])
                    })
                else:
                    frame_log.append({
                        'type': 'other',
                        'raw': repr(payload_str[:100])
                    })
                
                # Still process normally to see debug output
                original_on_frame(payload)
            except Exception as e:
                logger.error(f"Error in frame capture: {e}")
        
        ws_listener._on_frame_received = capture_all_frames
        
        # Initialize market data
        from market_data_service import MarketDataService
        mds = MarketDataService()
        mds.ws_listener = ws_listener
        
        if broker.page:
            await mds.initialize(broker.page)
        logger.info("[OK] WebSocket listener ready\n")
        
        # Navigate
        logger.info("[2] Navigating to NZD/CAD (OTC)...")
        try:
            await broker.navigate_to_asset('NZD/CAD (OTC)')
            logger.info("[OK] Navigated\n")
        except:
            logger.warning("[WARN] Navigation failed\n")
        
        # Capture for 8 seconds
        logger.info("[3] Capturing frames (8 seconds)...")
        start_time = time.time()
        while time.time() - start_time < 8:
            await asyncio.sleep(0.5)
            if int(time.time() - start_time) % 2 == 0:
                logger.info(f"   ⏱️ {int(time.time() - start_time)}s - Captured {len(frame_log)} frames so far")
        
        logger.info(f"\n[OK] Captured {len(frame_log)} frames\n")
        
        # Analyze frames
        logger.info("="*80)
        logger.info("📊 FRAME ANALYSIS")
        logger.info("="*80 + "\n")
        
        # Group by type
        by_type = {}
        for frame in frame_log:
            ftype = frame['type']
            by_type[ftype] = by_type.get(ftype, 0) + 1
        
        logger.info("Frame types received:")
        for ftype, count in sorted(by_type.items(), key=lambda x: -x[1]):
            logger.info(f"  {ftype}: {count}")
        
        # Show sample JSON frames
        json_frames = [f for f in frame_log if f['type'] == 'json_42']
        if json_frames:
            logger.info(f"\n📋 Sample JSON frames (first 20):")
            for i, frame in enumerate(json_frames[:20]):
                data = frame['data']
                logger.info(f"\n  Frame {i+1}: {type(data).__name__}")
                if isinstance(data, list):
                    if len(data) > 0:
                        logger.info(f"    [0] = {type(data[0]).__name__}: {repr(data[0])[:50]}")
                    if len(data) > 1:
                        logger.info(f"    [1] = {type(data[1]).__name__}: {repr(data[1])[:50]}")
                    if len(data) > 2:
                        logger.info(f"    [2] = {type(data[2]).__name__}: {repr(str(data[2])[:50])}")
                elif isinstance(data, dict):
                    logger.info(f"    Keys: {list(data.keys())}")
        
        # Show listener state
        logger.info(f"\n📡 WebSocket Listener State:")
        logger.info(f"   Messages processed: {ws_listener.message_count}")
        logger.info(f"   Quotes cached: {dict(ws_listener.quotes_cache)}")
        logger.info(f"   Candles for: {list(ws_listener.candles_cache.keys())}")
        
        for asset, candles in ws_listener.candles_cache.items():
            if candles:
                logger.info(f"      {asset}: {len(candles)} candles")
                for i, c in enumerate(candles[-3:]):
                    logger.info(f"        [{i}] close={c['close']}, time={c['time']}")
        
        # Close
        try:
            await broker._async_close()
        except:
            pass
        
    except Exception as e:
        logger.error(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    asyncio.run(capture_all_messages())