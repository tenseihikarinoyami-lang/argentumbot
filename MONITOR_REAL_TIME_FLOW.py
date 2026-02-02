#!/usr/bin/env python3
"""
REAL-TIME FLOW MONITOR
Connects to Chrome debugger and monitors:
1. WebSocket events arriving
2. Prices being extracted
3. Candles being built
4. Indicators being calculated
5. Signals being generated
"""

import asyncio
import json
import logging
import sys
from datetime import datetime
from collections import defaultdict

# Setup logging with timestamps
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(message)s',
    datefmt='%H:%M:%S'
)
logger = logging.getLogger(__name__)

# Counters for monitoring
stats = {
    'websocket_events': 0,
    'prices_extracted': 0,
    'prices_rejected': 0,
    'candles_created': 0,
    'signals_generated': 0,
    'timestamps': defaultdict(int),
}

def patch_interceptor():
    """Patch data_interceptor to add monitoring hooks"""
    try:
        from data_interceptor import WebSocketInterceptor
        
        original_process_asset = WebSocketInterceptor._process_asset_name_event
        original_process_socket = WebSocketInterceptor._process_socket_io_message
        original_add_candle = WebSocketInterceptor.add_candle
        
        def monitored_process_asset(self, event_type, payload_data):
            stats['websocket_events'] += 1
            
            # Extract asset name
            try:
                asset = WebSocketInterceptor.normalize_asset_name(event_type)
                
                if isinstance(payload_data, (int, float)):
                    num_value = float(payload_data)
                    
                    # Check against rules
                    if num_value > 1000000000:
                        stats['prices_rejected'] += 1
                        logger.info(f"⏭️  REJECT {asset}: {num_value:.0f} (Unix timestamp)")
                    elif 0 < num_value < 0.00001:
                        stats['prices_rejected'] += 1
                    elif isinstance(payload_data, int) and 0 <= num_value <= 255:
                        stats['prices_rejected'] += 1
                        logger.info(f"⏭️  REJECT {asset}: {num_value:.0f} (flag/metadata)")
                    elif num_value >= 0.0001 and num_value <= 10000000:
                        stats['prices_extracted'] += 1
                        logger.info(f"✅ PRICE {asset}: {num_value:.5f}")
                    else:
                        stats['prices_rejected'] += 1
            except:
                pass
            
            # Call original
            return original_process_asset(self, event_type, payload_data)
        
        def monitored_process_socket(self, data):
            # Check if it's ticker format
            if isinstance(data, list) and len(data) == 4:
                if isinstance(data[0], str) and isinstance(data[1], (int, float)) and isinstance(data[2], (int, float)):
                    logger.info(f"📡 TICKER FORMAT: {data[0]}, price={data[2]:.5f}")
            
            return original_process_socket(self, data)
        
        def monitored_add_candle(self, asset, timeframe, candle_data):
            stats['candles_created'] += 1
            logger.info(f"📊 CANDLE {asset} TF={timeframe}: o={candle_data.get('o'):.5f} c={candle_data.get('c'):.5f}")
            return original_add_candle(self, asset, timeframe, candle_data)
        
        WebSocketInterceptor._process_asset_name_event = monitored_process_asset
        WebSocketInterceptor._process_socket_io_message = monitored_process_socket
        WebSocketInterceptor.add_candle = monitored_add_candle
        
        logger.info("✅ Monitoring patches applied")
        return True
    except Exception as e:
        logger.error(f"❌ Failed to patch: {e}")
        return False

def patch_signal_generator():
    """Patch signal_generator to monitor signal generation"""
    try:
        from signal_generator import SignalGenerator
        
        original_generate = SignalGenerator.generate
        
        def monitored_generate(self, *args, **kwargs):
            result = original_generate(self, *args, **kwargs)
            if result:
                stats['signals_generated'] += 1
                logger.info(f"🎯 SIGNAL GENERATED: {result}")
            return result
        
        SignalGenerator.generate = monitored_generate
        logger.info("✅ Signal generator patches applied")
        return True
    except Exception as e:
        logger.error(f"⚠️  Could not patch signal generator: {e}")
        return False

async def monitor_loop():
    """Run monitoring loop"""
    print("\n" + "="*80)
    print("REAL-TIME FLOW MONITOR STARTED")
    print("="*80)
    print("Monitoring:")
    print("  • WebSocket events arriving")
    print("  • Price extraction (accepted vs rejected)")
    print("  • Candle creation")
    print("  • Signal generation")
    print("="*80 + "\n")
    
    last_stats = {k: 0 for k in stats}
    
    try:
        while True:
            await asyncio.sleep(5)
            
            # Print current stats
            changes = False
            if stats['websocket_events'] != last_stats['websocket_events']:
                print(f"\n📡 WebSocket Events: {stats['websocket_events']} (new: {stats['websocket_events'] - last_stats['websocket_events']})")
                changes = True
            
            if stats['prices_extracted'] != last_stats['prices_extracted']:
                print(f"✅ Prices Extracted: {stats['prices_extracted']} (new: {stats['prices_extracted'] - last_stats['prices_extracted']})")
                changes = True
            
            if stats['prices_rejected'] != last_stats['prices_rejected']:
                print(f"⏭️  Prices Rejected: {stats['prices_rejected']} (new: {stats['prices_rejected'] - last_stats['prices_rejected']})")
                changes = True
            
            if stats['candles_created'] != last_stats['candles_created']:
                print(f"📊 Candles Created: {stats['candles_created']} (new: {stats['candles_created'] - last_stats['candles_created']})")
                changes = True
            
            if stats['signals_generated'] != last_stats['signals_generated']:
                print(f"🎯 Signals Generated: {stats['signals_generated']} (new: {stats['signals_generated'] - last_stats['signals_generated']})")
                changes = True
            
            if changes:
                print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Snapshot taken")
            
            last_stats = {k: v for k, v in stats.items()}
    
    except KeyboardInterrupt:
        print("\n\n" + "="*80)
        print("MONITOR STOPPED")
        print("="*80)
        print(f"Final Statistics:")
        print(f"  WebSocket Events: {stats['websocket_events']}")
        print(f"  Prices Extracted: {stats['prices_extracted']}")
        print(f"  Prices Rejected: {stats['prices_rejected']}")
        print(f"  Candles Created: {stats['candles_created']}")
        print(f"  Signals Generated: {stats['signals_generated']}")
        print("="*80)

async def main():
    # Apply patches
    if not patch_interceptor():
        logger.error("Failed to apply monitoring patches")
        return 1
    
    patch_signal_generator()
    
    # Start monitoring
    try:
        await monitor_loop()
        return 0
    except Exception as e:
        logger.error(f"Monitor error: {e}")
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)