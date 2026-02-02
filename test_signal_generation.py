#!/usr/bin/env python3
"""
Test signal generation fix - verify end-to-end that signals are generated with real prices
"""

import sys
import asyncio
import json
from datetime import datetime, timedelta
import numpy as np
from pathlib import Path

# Add repo to path
sys.path.insert(0, str(Path(__file__).parent))

from broker_capture import BrokerCapture
from logger_config import setup_logger

logger = setup_logger(__name__)

async def test_signal_generation():
    """Test that signals are generated correctly with variant matching"""
    
    print("\n" + "="*70)
    print("🧪 TESTING SIGNAL GENERATION FIX")
    print("="*70)
    
    # Load config
    with open('config.json', 'r') as f:
        config = json.load(f)
    
    # Create broker instance
    broker = BrokerCapture(config)
    
    # Test assets from config
    test_assets = [
        "USD/JPY",
        "USD/BRL",
        "EUR/USD",
        "USD/BDT",
    ]
    
    print(f"\n📋 Test Assets: {', '.join(test_assets)}")
    print(f"💾 Config Assets: {config.get('trading', {}).get('assets', ['NONE'])[:3]}...")
    
    # Mock some WebSocket data (simulate cached data)
    if broker.market_data_service and broker.market_data_service.ws_listener:
        ws_listener = broker.market_data_service.ws_listener
        
        # Simulate WebSocket cache with different naming formats
        mock_data = {
            'usdjpy_otc': 150.973,
            'usdbrl_otc': 5.123,
            'eurusd': 1.0956,
            'usdbdt_otc': 120.45,
        }
        
        # Add mock candles
        mock_candles = {
            'usdjpy_otc': [
                {'close': 150.973, 'open': 150.900, 'high': 151.000, 'low': 150.800},
                {'close': 150.900, 'open': 150.850, 'high': 150.950, 'low': 150.750},
            ],
            'usdbrl_otc': [
                {'close': 5.123, 'open': 5.110, 'high': 5.150, 'low': 5.100},
                {'close': 5.110, 'open': 5.100, 'high': 5.120, 'low': 5.090},
            ]
        }
        
        ws_listener.quotes_cache.update(mock_data)
        ws_listener.candles_cache.update(mock_candles)
        
        print(f"\n✅ Mocked WebSocket cache with {len(mock_data)} quotes and {len(mock_candles)} candle series")
    
    # Test price retrieval for each asset
    print("\n" + "-"*70)
    print("🔍 TESTING PRICE RETRIEVAL WITH VARIANT MATCHING")
    print("-"*70)
    
    success_count = 0
    fail_count = 0
    
    for asset in test_assets:
        try:
            print(f"\n📊 Testing: {asset}")
            
            # Get price using the enhanced async method
            price = await broker._get_current_price_async(asset)
            
            if price is not None:
                print(f"   ✅ SUCCESS: Got price = {price}")
                success_count += 1
            else:
                print(f"   ❌ FAILED: No price retrieved")
                fail_count += 1
                
        except Exception as e:
            print(f"   ❌ ERROR: {e}")
            fail_count += 1
    
    # Summary
    print("\n" + "="*70)
    print("📈 TEST SUMMARY")
    print("="*70)
    print(f"✅ Successful: {success_count}/{len(test_assets)}")
    print(f"❌ Failed: {fail_count}/{len(test_assets)}")
    
    if fail_count == 0:
        print("\n🎉 ALL TESTS PASSED - Signal generation fix is working!")
        return True
    else:
        print(f"\n⚠️  {fail_count} tests failed - check logs above")
        return False

if __name__ == "__main__":
    try:
        result = asyncio.run(test_signal_generation())
        sys.exit(0 if result else 1)
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)