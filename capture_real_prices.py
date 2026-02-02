"""
Capture and analyze real WebSocket frame structures to extract actual prices
"""
import asyncio
import logging
import json
import time
from typing import Dict, List, Any, Optional
from datetime import datetime
import struct

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(message)s'
)
logger = logging.getLogger(__name__)

class WebSocketFrameAnalyzer:
    """Analyze WebSocket frames to extract price data"""
    
    def __init__(self):
        self.frames_captured = []
        self.price_candidates = {}
        self.asset_prices = {}
        self.frame_structures = {}
        self.current_asset = None
        
    def analyze_frame(self, frame_data: bytes, frame_type: str):
        """Analyze a single frame"""
        try:
            self.frames_captured.append({
                'timestamp': datetime.now().isoformat(),
                'type': frame_type,
                'size': len(frame_data),
                'raw': frame_data[:200]  # First 200 bytes
            })
            
            # Parse based on type
            if frame_type == 'list':  # \x04[
                self._parse_list_frame(frame_data)
            elif frame_type == 'dict':  # \x04{
                self._parse_dict_frame(frame_data)
                
        except Exception as e:
            logger.error(f"Error analyzing frame: {e}")
    
    def _parse_list_frame(self, data: bytes):
        """Parse list-type frames"""
        try:
            # MessagePack format: \x04[ means array
            # Try to extract numeric values
            values = []
            pos = 2  # Skip \x04[
            
            while pos < len(data):
                byte = data[pos]
                
                # Check for different data types
                if byte == 0xcb:  # Float64
                    if pos + 8 < len(data):
                        val = struct.unpack('>d', data[pos+1:pos+9])[0]
                        values.append(val)
                        pos += 9
                    else:
                        break
                elif byte == 0xca:  # Float32
                    if pos + 4 < len(data):
                        val = struct.unpack('>f', data[pos+1:pos+5])[0]
                        values.append(val)
                        pos += 5
                    else:
                        break
                elif byte >= 0xcc and byte <= 0xcf:  # Integer types
                    pos += 1
                elif byte >= 0xd0 and byte <= 0xd3:  # Signed int
                    pos += 1
                elif byte >= 0xc0 and byte <= 0xc3:  # Nil/boolean
                    pos += 1
                elif byte >= 0xa0 and byte <= 0xbf:  # String
                    length = byte & 0x1f
                    text = data[pos+1:pos+1+length].decode('utf-8', errors='ignore')
                    if self._looks_like_asset_name(text):
                        self.current_asset = text
                        logger.info(f"   📍 Asset detected: {text}")
                    pos += 1 + length
                else:
                    pos += 1
                    
            if values:
                logger.info(f"   💰 Numeric values in frame: {values}")
                for val in values:
                    if self._is_valid_price(val):
                        logger.info(f"   ✅ VALID PRICE FOUND: {val}")
                        if self.current_asset:
                            self.asset_prices[self.current_asset] = val
                    elif self._is_unix_timestamp(val):
                        logger.info(f"   ⏰ Unix timestamp: {val}")
                        
        except Exception as e:
            logger.error(f"Error parsing list frame: {e}")
    
    def _parse_dict_frame(self, data: bytes):
        """Parse dictionary-type frames"""
        try:
            # Look for OHLC patterns: [open, high, low, close]
            logger.info(f"   📦 Dict frame (size={len(data)})")
        except Exception as e:
            logger.error(f"Error parsing dict frame: {e}")
    
    def _looks_like_asset_name(self, text: str) -> bool:
        """Check if text looks like an asset name"""
        text = text.upper()
        return any(x in text for x in ['NZDC', 'USDB', 'EUR', 'GBP', 'JPY', 'OTC'])
    
    def _is_valid_price(self, value: float) -> bool:
        """Check if value looks like a valid trading price"""
        if not isinstance(value, (int, float)):
            return False
        
        # Price range for Quotex assets
        # Most forex: 0.5-2.5
        # OTC: 0.00001-100000
        return 0.00001 <= abs(value) <= 100000
    
    def _is_unix_timestamp(self, value: float) -> bool:
        """Check if value is a Unix timestamp"""
        # Unix timestamps for Oct 2025 are ~1.76 billion
        return value > 1000000000 and value < 2000000000
    
    def report(self):
        """Print analysis report"""
        logger.info("\n" + "="*80)
        logger.info("📊 WEBSOCKET FRAME ANALYSIS REPORT")
        logger.info("="*80)
        logger.info(f"Total frames captured: {len(self.frames_captured)}")
        logger.info(f"Assets with prices: {self.asset_prices}")
        logger.info("="*80 + "\n")
        return self.asset_prices


async def capture_websocket_frames():
    """Capture and analyze WebSocket frames"""
    from broker_capture import BrokerCapture
    from market_data_service import MarketDataService
    
    logger.info("🚀 Starting WebSocket frame capture...\n")
    
    # Initialize broker
    logger.info("[1] Initializing broker...")
    try:
        broker = BrokerCapture(broker='quotex')
        await broker._start_async(headless=False)
        logger.info("[OK] Broker connected\n")
    except Exception as e:
        logger.error(f"[ERROR] Failed to connect: {e}\n")
        return
    
    # Initialize market data service
    logger.info("[2] Initializing market data service...")
    try:
        market_data = MarketDataService(broker, {})
        logger.info("[OK] Market data service started\n")
    except Exception as e:
        logger.error(f"[ERROR] Failed to initialize market data: {e}\n")
        return
    
    # Navigate to asset
    logger.info("[3] Navigating to NZD/CAD (OTC)...")
    try:
        await broker.navigate_to_asset('NZD/CAD (OTC)')
        logger.info("[OK] Navigated to NZD/CAD (OTC)\n")
    except Exception as e:
        logger.error(f"[ERROR] Navigation failed: {e}\n")
    
    # Capture frames
    analyzer = WebSocketFrameAnalyzer()
    logger.info("[4] Capturing WebSocket frames for 10 seconds...\n")
    
    start_time = time.time()
    frame_count = 0
    
    # Hook into market data to capture frames
    original_on_frame = market_data.on_frame_received
    
    def capture_frame(asset: str, frame_type: str, data: bytes):
        nonlocal frame_count
        frame_count += 1
        analyzer.analyze_frame(data, frame_type)
        if frame_count % 100 == 0:
            logger.info(f"   📈 Captured {frame_count} frames...")
        if original_on_frame:
            original_on_frame(asset, frame_type, data)
    
    market_data.on_frame_received = capture_frame
    
    # Wait for frames
    while time.time() - start_time < 10:
        await asyncio.sleep(0.1)
    
    logger.info(f"\n[OK] Captured {frame_count} frames\n")
    
    # Report findings
    prices = analyzer.report()
    
    if prices:
        logger.info("✅ SUCCESS! Real prices captured from WebSocket!")
        for asset, price in prices.items():
            logger.info(f"   {asset}: {price}")
    else:
        logger.warning("❌ Could not extract prices from WebSocket frames")
        logger.info("\n📋 Sample frames captured:")
        for i, frame in enumerate(analyzer.frames_captured[:5]):
            logger.info(f"   Frame {i}: type={frame['type']}, size={frame['size']}")
    
    # Clean up
    logger.info("\n[5] Closing broker...")
    try:
        await broker._async_close()
        logger.info("[OK] Closed")
    except:
        pass


if __name__ == '__main__':
    asyncio.run(capture_websocket_frames())