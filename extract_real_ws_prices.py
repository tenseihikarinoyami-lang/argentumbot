"""
Extract real WebSocket price data by analyzing complete frame structures
"""
import asyncio
import logging
import json
import base64
from typing import Any, Dict, List, Optional
from datetime import datetime
import struct

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

class DetailedWSAnalyzer:
    """Analyze WebSocket frames in detail to extract price data"""
    
    def __init__(self):
        self.frames = []
        self.asset_events = {}  # Track all events for each asset
        self.raw_frames = []  # Store raw frame data for analysis
        
    def capture_frame(self, frame_num: int, payload: bytes):
        """Capture and analyze a raw frame"""
        try:
            payload_str = payload.decode('utf-8', errors='ignore')
            
            # Store raw for later analysis
            self.raw_frames.append({
                'num': frame_num,
                'size': len(payload),
                'raw_str': payload_str[:300],
                'raw_bytes': payload[:100]
            })
            
            # Parse based on format
            if payload_str.startswith('42'):  # socket.io message
                try:
                    json_str = payload_str[2:]
                    data = json.loads(json_str)
                    self._analyze_json_structure(frame_num, data)
                except:
                    pass
            elif payload_str.startswith('\x04'):  # Binary socket.io
                self._analyze_binary_frame(frame_num, payload_str)
                
        except Exception as e:
            logger.error(f"Error capturing frame {frame_num}: {e}")
    
    def _analyze_json_structure(self, frame_num: int, data: Any):
        """Analyze JSON structure in detail"""
        logger.info(f"\n📄 [FRAME-{frame_num}] JSON Structure:")
        self._print_structure(data, indent=1)
    
    def _analyze_binary_frame(self, frame_num: int, payload_str: str):
        """Analyze binary frames"""
        prefix = payload_str[1:3] if len(payload_str) > 2 else ""
        logger.info(f"\n📦 [FRAME-{frame_num}] Binary frame, prefix: {repr(prefix)}, size: {len(payload_str)}")
        logger.info(f"   Raw: {repr(payload_str[:100])}")
    
    def _print_structure(self, obj: Any, indent: int = 0):
        """Print object structure"""
        prefix = "  " * indent
        
        if isinstance(obj, dict):
            logger.info(f"{prefix}Dict with {len(obj)} keys:")
            for key, val in list(obj.items())[:10]:
                logger.info(f"{prefix}  {key}: {type(val).__name__}")
                if isinstance(val, (list, dict)) and len(str(val)) < 100:
                    self._print_structure(val, indent + 2)
        elif isinstance(obj, list):
            logger.info(f"{prefix}List with {len(obj)} items:")
            for i, item in enumerate(obj[:5]):
                logger.info(f"{prefix}  [{i}] {type(item).__name__}: {repr(str(item)[:50])}")
        else:
            logger.info(f"{prefix}{type(obj).__name__}: {repr(obj)}")


async def analyze_ws_structures():
    """Connect and analyze WebSocket frame structures"""
    from broker_capture import BrokerCapture
    from data_interceptor import WebSocketInterceptor
    import time
    
    logger.info("\n" + "="*80)
    logger.info("🔍 DETAILED WEBSOCKET STRUCTURE ANALYZER")
    logger.info("="*80 + "\n")
    
    try:
        # Initialize
        logger.info("[1] Initializing broker...")
        broker = BrokerCapture(broker='quotex')
        await broker._start_async(headless=False)
        logger.info("[OK] Broker connected\n")
        
        # Initialize WebSocket listener with custom handler
        logger.info("[2] Setting up WebSocket capture...")
        ws_listener = WebSocketInterceptor()
        
        analyzer = DetailedWSAnalyzer()
        frame_count = [0]
        
        # Override frame handler to capture details
        original_on_frame = ws_listener._on_frame_received
        
        def capture_detailed(payload):
            frame_count[0] += 1
            if frame_count[0] <= 200:  # Capture first 200 frames
                analyzer.capture_frame(frame_count[0], payload)
            if frame_count[0] % 50 == 0:
                logger.info(f"\n✓ Captured {frame_count[0]} frames so far...\n")
            # Still process normally
            original_on_frame(payload)
        
        ws_listener._on_frame_received = capture_detailed
        
        # Initialize market data with custom listener
        from market_data_service import MarketDataService
        mds = MarketDataService()
        mds.ws_listener = ws_listener
        
        if broker.page:
            await mds.initialize(broker.page)
        logger.info("[OK] WebSocket listener ready\n")
        
        # Navigate and capture
        logger.info("[3] Navigating to NZD/CAD (OTC)...")
        try:
            await broker.navigate_to_asset('NZD/CAD (OTC)')
            logger.info("[OK] Navigated\n")
        except:
            pass
        
        # Capture for 10 seconds
        logger.info("[4] Capturing frames (10 seconds)...")
        start_time = time.time()
        while time.time() - start_time < 10:
            await asyncio.sleep(0.5)
        
        logger.info(f"\n[OK] Captured {frame_count[0]} frames\n")
        
        # Report
        logger.info("\n" + "="*80)
        logger.info("📊 ANALYSIS SUMMARY")
        logger.info("="*80 + "\n")
        
        logger.info(f"Total frames captured: {frame_count[0]}")
        logger.info(f"\n🎯 WebSocket Listener State:")
        logger.info(f"   Quotes cache: {dict(ws_listener.quotes_cache)}")
        logger.info(f"   Assets with candles: {list(ws_listener.candles_cache.keys())}")
        
        for asset, candles in ws_listener.candles_cache.items():
            if candles:
                prices = [c['close'] for c in candles[-5:]]
                logger.info(f"   {asset}: {len(candles)} candles, latest prices: {prices}")
        
        logger.info(f"\n📋 Raw frame samples (first 10):")
        for frame in analyzer.raw_frames[:10]:
            logger.info(f"   Frame {frame['num']}: size={frame['size']}, prefix={repr(frame['raw_str'][:20])}")
        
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
    asyncio.run(analyze_ws_structures())