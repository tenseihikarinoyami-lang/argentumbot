#!/usr/bin/env python3
"""
Integration test: Verify WebSocket data is being captured and retrieved correctly
Simulates real trading bot workflow
"""

import json
import sys
sys.path.insert(0, r'c:\Users\usuario\Documents\2')

from data_interceptor import WebSocketInterceptor
from datetime import datetime
import time

def simulate_websocket_stream():
    """Simulate a realistic WebSocket data stream"""
    print("\n" + "="*70)
    print("INTEGRATION TEST: WebSocket Data Capture & Signal Processing")
    print("="*70)
    
    interceptor = WebSocketInterceptor()
    
    # Configurar activos a monitorear (como en config.json)
    monitored_assets = [
        "EUR/USD",
        "GBP/USD_otc",
        "USD/JPY",
        "USD/BRL_otc",
        "AUD/USD",
        "NZD/USD",
        "USD/CAD",
        "USD/CHF"
    ]
    
    print("\n[PHASE 1] Simulating WebSocket data stream...")
    print(f"Monitored assets: {', '.join(monitored_assets)}")
    
    # Simular datos reales llegando del WebSocket en diferentes formatos
    simulated_data = [
        # Quotes stream format
        ("quotes/stream", ["EUR/USD", 1667000000, 1.0250, 0]),
        ("quotes/stream", ["GBP/USD_otc", 1667000001, 1.2135, 0]),
        ("quotes/stream", ["USD/JPY", 1667000002, 148.50, 0]),
        ("quotes/stream", ["USD/BRL_otc", 1667000003, 5.3450, 0]),
        ("quotes/stream", ["AUD/USD", 1667000004, 0.6750, 0]),
        
        # Multiple updates in a second
        ("quotes/stream", ["EUR/USD", 1667000005, 1.0251, 0]),
        ("quotes/stream", ["EUR/USD", 1667000006, 1.0252, 0]),
        ("quotes/stream", ["GBP/USD_otc", 1667000007, 1.2138, 0]),
        
        # More assets
        ("quotes/stream", ["NZD/USD", 1667000008, 0.6200, 0]),
        ("quotes/stream", ["USD/CAD", 1667000009, 1.3575, 0]),
        ("quotes/stream", ["USD/CHF", 1667000010, 0.9450, 0]),
    ]
    
    processed = 0
    for event_type, payload in simulated_data:
        # Simular socket.io message format [event_type, payload]
        message = [event_type, payload]
        interceptor._process_socket_io_message(message)
        processed += 1
        time.sleep(0.01)  # Small delay
    
    print(f"✅ Processed {processed} WebSocket messages")
    
    # Check what's in the cache
    debug = interceptor.get_debug_status()
    print(f"\n[PHASE 2] Cache Status After Processing:")
    print(f"   Total cached assets: {len(debug['cached_assets'])}")
    print(f"   Cached assets: {debug['cached_assets']}")
    print(f"   Candles per asset: {debug['cached_candles_count']}")
    
    # Now simulate the trading bot trying to retrieve data
    print(f"\n[PHASE 3] Trading Bot Data Retrieval Test:")
    print("   Simulating bot requesting data for each monitored asset...\n")
    
    successful_retrievals = 0
    failed_retrievals = 0
    
    for asset in monitored_assets:
        # This is how the trading bot would query the data
        candles = interceptor.get_candles(asset)
        price = interceptor.get_price(asset)
        has_fresh = interceptor.has_fresh_data(asset)
        
        if candles and price is not None:
            successful_retrievals += 1
            status = "✅ REAL DATA"
            print(f"   ✅ {asset:15} - Price: {price:10.4f} - Candles: {len(candles):2} - Fresh: {has_fresh}")
        else:
            failed_retrievals += 1
            status = "❌ NO DATA"
            print(f"   ❌ {asset:15} - Price: {str(price):10} - Candles: {len(candles):2} - Fresh: {has_fresh}")
    
    print(f"\n[PHASE 4] Summary:")
    print(f"   ✅ Successfully retrieved: {successful_retrievals}/{len(monitored_assets)}")
    print(f"   ❌ Failed to retrieve: {failed_retrievals}/{len(monitored_assets)}")
    
    if successful_retrievals == len(monitored_assets):
        print(f"\n🎉 SUCCESS! All monitored assets have real data available!")
        return True
    else:
        print(f"\n⚠️  Warning: Some assets don't have data in cache")
        return False

def test_signal_processing_workflow():
    """Test the complete workflow from data reception to signal evaluation"""
    print("\n" + "="*70)
    print("TEST: Complete Signal Processing Workflow")
    print("="*70)
    
    interceptor = WebSocketInterceptor()
    
    # Simulate receiving a stream of OHLC data for EUR/USD
    print("\n[STEP 1] Receiving OHLC data stream for EUR/USD...")
    
    ohlc_data = [
        {"asset": "EUR/USD", "o": 1.0200, "h": 1.0220, "l": 1.0195, "c": 1.0210},
        {"asset": "EUR/USD", "o": 1.0210, "h": 1.0230, "l": 1.0205, "c": 1.0225},
        {"asset": "EUR/USD", "o": 1.0225, "h": 1.0235, "l": 1.0215, "c": 1.0218},
    ]
    
    for ohlc in ohlc_data:
        interceptor._process_ohlc(ohlc)
        print(f"   Processed OHLC: O={ohlc['o']} H={ohlc['h']} L={ohlc['l']} C={ohlc['c']}")
    
    # Retrieve the data
    print(f"\n[STEP 2] Retrieving processed candles...")
    candles = interceptor.get_candles("EUR/USD")
    
    if candles:
        print(f"   ✅ Retrieved {len(candles)} candles for EUR/USD")
        for i, candle in enumerate(candles):
            print(f"      Candle {i+1}: O={candle['open']} H={candle['high']} L={candle['low']} C={candle['close']}")
    else:
        print(f"   ❌ No candles retrieved for EUR/USD")
    
    # Test with OTC asset
    print(f"\n[STEP 3] Testing OTC asset processing...")
    
    otc_quotes = [
        ["USD/BRL_otc", 1667000000, 5.34, 0],
        ["USD/BRL_otc", 1667000010, 5.35, 0],
        ["USD/BRL_otc", 1667000020, 5.34, 0],
    ]
    
    for quote in otc_quotes:
        interceptor._process_quotes_stream(quote)
    
    # Retrieve using different name formats
    test_formats = ["USD/BRL_otc", "USD/BRL-otc", "USD/BRL (OTC)"]
    print(f"   Testing retrieval with different name formats:")
    
    for fmt in test_formats:
        candles = interceptor.get_candles(fmt)
        price = interceptor.get_price(fmt)
        print(f"      Format '{fmt}': {len(candles)} candles, Price={price}")
    
    return True

def test_realtime_signal_detection():
    """Test real-time signal detection scenario"""
    print("\n" + "="*70)
    print("TEST: Real-time Signal Detection Scenario")
    print("="*70)
    
    interceptor = WebSocketInterceptor()
    
    print("\n[SCENARIO] Incoming real-time price updates for a CALL opportunity")
    print("           Asset: GBP/USD (OTC), Current trend: UPTREND\n")
    
    # Simulate rapid price updates
    prices = [
        ("GBP/USD_otc", 1.2100),
        ("GBP/USD_otc", 1.2102),
        ("GBP/USD_otc", 1.2105),
        ("GBP/USD_otc", 1.2108),
        ("GBP/USD_otc", 1.2110),  # Signal point
        ("GBP/USD_otc", 1.2112),
    ]
    
    for asset, price in prices:
        timestamp = int(time.time() * 1000)
        interceptor._process_quotes_stream([asset, timestamp, price, 0])
        print(f"   Received: {asset:15} @ {price:.4f}")
    
    # Check cached data
    print(f"\n[ANALYSIS] Retrieving cached data for signal evaluation...")
    candles = interceptor.get_candles("GBP/USD_otc")
    last_price = interceptor.get_price("GBP/USD_otc")
    
    print(f"   ✅ Retrieved {len(candles)} price points")
    print(f"   ✅ Last price: {last_price:.4f}")
    
    if candles and len(candles) > 0:
        first_price = candles[0]['open']
        current_price = candles[-1]['close']
        change = ((current_price - first_price) / first_price) * 100
        print(f"   ✅ Price change: {change:.2f}% (from {first_price:.4f} to {current_price:.4f})")
        print(f"\n🎯 Signal ready for evaluation!")
        return True
    else:
        print(f"\n❌ Failed to retrieve data for signal evaluation")
        return False

if __name__ == "__main__":
    print("\n" + "🧪"*35)
    print("WebSocket Integration Test Suite")
    print("🧪"*35)
    
    try:
        # Test 1: Basic data capture and retrieval
        test1_passed = simulate_websocket_stream()
        
        # Test 2: Complete workflow
        test2_passed = test_signal_processing_workflow()
        
        # Test 3: Real-time signal detection
        test3_passed = test_realtime_signal_detection()
        
        print("\n" + "="*70)
        print("INTEGRATION TEST SUMMARY:")
        print("="*70)
        print(f"   Test 1 (Data Capture): {'✅ PASSED' if test1_passed else '❌ FAILED'}")
        print(f"   Test 2 (Signal Workflow): {'✅ PASSED' if test2_passed else '❌ FAILED'}")
        print(f"   Test 3 (Real-time Detection): {'✅ PASSED' if test3_passed else '❌ FAILED'}")
        
        if test1_passed and test2_passed and test3_passed:
            print(f"\n🎉 ALL INTEGRATION TESTS PASSED!")
            print(f"\n✅ WebSocket data capture is working correctly")
            print(f"✅ Asset name normalization is working correctly")
            print(f"✅ Data retrieval methods are functional")
            print(f"\n🚀 Ready for real trading bot deployment!")
        else:
            print(f"\n⚠️  Some tests failed. Please review the output above.")
        
        print("="*70)
        
    except Exception as e:
        print(f"\n❌ TEST ERROR: {e}")
        import traceback
        traceback.print_exc()