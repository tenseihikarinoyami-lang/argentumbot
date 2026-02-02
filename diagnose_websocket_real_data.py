#!/usr/bin/env python3
"""
DIAGNOSTIC SCRIPT - Capture ALL WebSocket data from Quotex in real-time
Identifies what data Quotex is actually sending
"""

import asyncio
import json
import logging
from datetime import datetime
from playwright.async_api import async_playwright, Page
from collections import defaultdict

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class WebSocketDataCapture:
    def __init__(self):
        self.received_data = defaultdict(list)
        self.frame_count = 0
        self.ws_connection = None
        self.events_seen = set()
        
    async def connect_and_capture(self):
        """Connect to Chrome and capture WebSocket data"""
        try:
            logger.info("=" * 80)
            logger.info("WEBSOCKET DATA DIAGNOSTIC - REAL-TIME CAPTURE")
            logger.info("=" * 80)
            
            playwright = await async_playwright().start()
            
            # Connect to existing Chrome instance
            logger.info("\n🔍 Connecting to Chrome on port 9222...")
            browser = await playwright.chromium.connect_over_cdp('http://localhost:9222')
            
            # Get Quotex page
            context = browser.contexts[0]
            quotex_page = None
            
            for page in context.pages:
                if 'qxbroker' in page.url.lower():
                    quotex_page = page
                    break
            
            if not quotex_page:
                logger.error("❌ Quotex page not found!")
                return
                
            logger.info(f"✅ Found Quotex page: {quotex_page.url}")
            await quotex_page.bring_to_front()
            
            # Listen to WebSocket
            quotex_page.on('websocket', self._on_websocket)
            
            logger.info("\n⏳ Capturing WebSocket data for 60 seconds...")
            logger.info("(Watching for all events - timestamps, prices, candles, etc.)\n")
            
            # Wait 60 seconds
            await asyncio.sleep(60)
            
            logger.info("\n" + "=" * 80)
            logger.info("DIAGNOSTIC SUMMARY")
            logger.info("=" * 80)
            self._print_summary()
            
            await browser.close()
            await playwright.stop()
            
        except Exception as e:
            logger.error(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()
    
    def _on_websocket(self, ws):
        """Listen to WebSocket connection"""
        logger.info(f"📡 WebSocket connected: {ws.url[:60]}...")
        ws.on('framereceived', self._on_frame_received)
    
    def _on_frame_received(self, payload):
        """Capture every WebSocket frame"""
        self.frame_count += 1
        
        try:
            payload_str = payload.decode('utf-8', errors='ignore')
            
            # Strip socket.io prefix if present
            if payload_str.startswith('42'):
                payload_str = payload_str[2:]
            elif payload_str.startswith('\x04'):
                payload_str = payload_str[1:]
            
            # Try to parse as JSON
            try:
                data = json.loads(payload_str)
                self._process_data(data)
            except:
                # Not JSON, just log the raw payload
                if len(payload_str) < 200:
                    logger.info(f"   [RAW] Frame #{self.frame_count}: {payload_str[:100]}")
        
        except Exception as e:
            pass
    
    def _process_data(self, data):
        """Process and analyze WebSocket data"""
        if isinstance(data, list) and len(data) >= 1:
            event_type = str(data[0])
            payload = data[1] if len(data) > 1 else None
            
            # Track unique events
            self.events_seen.add(event_type)
            self.received_data[event_type].append(payload)
            
            # Log interesting events
            if 'otc' in event_type.lower() or payload is not None:
                log_msg = f"   [EVENT] {event_type}"
                
                if isinstance(payload, (int, float)):
                    log_msg += f" → {payload}"
                    
                    # Check if it's a timestamp
                    if payload > 1000000000:
                        log_msg += " (TIMESTAMP)"
                    else:
                        log_msg += " (PRICE?)"
                        
                elif isinstance(payload, dict):
                    log_msg += f" → Dict with keys: {list(payload.keys())[:5]}"
                elif isinstance(payload, list):
                    log_msg += f" → List of {len(payload)} items"
                
                logger.info(log_msg)
        
        elif isinstance(data, dict):
            logger.info(f"   [DICT] Keys: {list(data.keys())[:10]}")
            self.received_data['dict_data'].append(data)
    
    def _print_summary(self):
        """Print diagnostic summary"""
        logger.info(f"\n📊 Total frames captured: {self.frame_count}")
        logger.info(f"📊 Unique events detected: {len(self.events_seen)}")
        
        logger.info("\n🔍 Events received:")
        for event in sorted(self.events_seen):
            count = len(self.received_data[event])
            logger.info(f"   - {event}: {count} times")
        
        logger.info("\n📋 Sample data from each event:")
        for event in sorted(self.events_seen)[:20]:
            samples = self.received_data[event][:3]
            logger.info(f"\n   Event: {event}")
            for i, sample in enumerate(samples):
                if isinstance(sample, (int, float)):
                    logger.info(f"      Sample {i+1}: {sample}")
                else:
                    logger.info(f"      Sample {i+1}: {str(sample)[:100]}")


async def main():
    capture = WebSocketDataCapture()
    await capture.connect_and_capture()


if __name__ == '__main__':
    asyncio.run(main())