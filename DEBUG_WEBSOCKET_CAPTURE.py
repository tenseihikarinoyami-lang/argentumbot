#!/usr/bin/env python3
"""
DEBUG: Monitor WebSocket capture in real-time
This script runs the bot and monitors what data is being captured by the WebSocket listener
"""

import asyncio
import sys
import time
from broker_capture import BrokerCapture
from logger_config import setup_logger

logger = setup_logger(__name__)

async def main():
    logger.info("=" * 80)
    logger.info("[DEBUG] WebSocket Capture Monitor")
    logger.info("=" * 80)
    logger.info("\n[1] Initializing BrokerCapture...")
    
    broker = BrokerCapture('quotex', use_existing=True)
    
    logger.info("\n[2] Connecting to browser...")
    await broker.initialize()
    
    logger.info("\n[3] Waiting 5 seconds for initial WebSocket capture...")
    for i in range(5):
        status = broker.market_data_service.ws_listener.get_debug_status()
        logger.info(f"\n   [{i}s] WebSocket Status:")
        logger.info(f"        Message Count: {status['message_count']}")
        logger.info(f"        Frame Types: {status['frame_types']}")
        logger.info(f"        Cached Assets: {status['cached_assets']}")
        logger.info(f"        Cached Candles: {status['cached_candles_count']}")
        
        if status['message_count'] == 0:
            logger.info(f"        ⚠️  WARNING: No WebSocket messages received yet!")
        
        await asyncio.sleep(1)
    
    logger.info("\n[4] Attempting to change asset...")
    success = await broker._change_asset_on_chart_async("USD/CAD")
    logger.info(f"    Change result: {success}")
    
    logger.info("\n[5] Waiting 8 seconds after asset change...")
    for i in range(8):
        status = broker.market_data_service.ws_listener.get_debug_status()
        logger.info(f"\n   [{i}s post-change] WebSocket Status:")
        logger.info(f"        Message Count: {status['message_count']}")
        logger.info(f"        Cached Assets: {status['cached_assets']}")
        
        # Try to get price
        price = broker.get_current_price("USD/CAD")
        logger.info(f"        Current Price USD/CAD: {price}")
        
        await asyncio.sleep(1)
    
    logger.info("\n[6] Final Status:")
    status = broker.market_data_service.ws_listener.get_debug_status()
    logger.info(f"    Total messages received: {status['message_count']}")
    logger.info(f"    Frame types: {status['frame_types']}")
    logger.info(f"    Assets with cache: {status['cached_assets']}")
    logger.info(f"    Recent events: {status['recent_events']}")
    
    logger.info("\n" + "=" * 80)
    logger.info("[RESULT] If 'Cached Assets' is empty, WebSocket listener is NOT working")
    logger.info("=" * 80)

if __name__ == "__main__":
    asyncio.run(main())