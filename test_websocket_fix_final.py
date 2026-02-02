#!/usr/bin/env python3
"""
Test script to verify WebSocket data capture fix
Tests normalization, parsing, and data retrieval
"""

import json
import sys
from data_interceptor import DataInterceptor

def test_normalize_asset_names():
    """Test asset name normalization"""
    print("\n" + "="*70)
    print("TEST 1: Asset Name Normalization")
    print("="*70)
    
    test_cases = [
        ("USD/BRL_otc", "USD/BRL (OTC)"),
        ("EUR/USD_otc", "EUR/USD (OTC)"),
        ("GBP/USD-otc", "GBP/USD (OTC)"),
        ("EUR/USD", "EUR/USD"),
        ("GBP/USD (OTC)", "GBP/USD (OTC)"),
        ("USD/JPY", "USD/JPY"),
    ]
    
    all_passed = True
    for input_name, expected in test_cases:
        result = DataInterceptor.normalize_asset_name(input_name)
        passed = result == expected
        all_passed = all_passed and passed
        
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status}: '{input_name}' → '{result}' (expected: '{expected}')")
    
    return all_passed


def test_frame_parsing():
    """Test different frame formats"""
    print("\n" + "="*70)
    print("TEST 2: Frame Format Parsing")
    print("="*70)
    
    interceptor = DataInterceptor()
    all_passed = True
    
    # Test data in different formats
    test_frames = [
        {
            "name": "Socket.io 42 format (EUR/USD)",
            "payload": '42["quote/stream", {"asset": "EUR/USD", "price": 1.0956}]',
            "should_work": True,
            "expected_asset": "EUR/USD",
        },
        {
            "name": "Socket.io \\x04[ format (GBP/USD_otc)",
            "payload": '\x04["quote/stream", {"asset": "GBP/USD_otc", "price": 1.2567}]',
            "should_work": True,
            "expected_asset": "GBP/USD (OTC)",
        },
        {
            "name": "Direct JSON format after normalization",
            "payload": '["quote/stream", {"asset": "USD/JPY_otc", "price": 144.5}]',
            "should_work": True,
            "expected_asset": "USD/JPY (OTC)",
        },
    ]
    
    for test in test_frames:
        try:
            # Simulate frame reception
            interceptor._on_frame_received(test["payload"])
            
            # Check if data was cached
            found = False
            cached_assets = list(interceptor.quotes_cache.keys())
            
            for asset in cached_assets:
                if test["expected_asset"] in asset or asset in test["expected_asset"]:
                    found = True
                    break
            
            passed = test["should_work"] and (found or test["expected_asset"] in str(interceptor.quotes_cache))
            all_passed = all_passed and passed
            
            status = "✅ PASS" if passed else "❌ FAIL"
            print(f"{status}: {test['name']}")
            if not passed:
                print(f"      Expected asset: {test['expected_asset']}")
                print(f"      Cached assets: {cached_assets}")
                
        except Exception as e:
            all_passed = False
            print(f"❌ FAIL: {test['name']} - {str(e)}")
    
    return all_passed


def test_data_retrieval():
    """Test data retrieval from cache"""
    print("\n" + "="*70)
    print("TEST 3: Data Retrieval from Cache")
    print("="*70)
    
    interceptor = DataInterceptor()
    all_passed = True
    
    # Add test data manually
    interceptor.candles_cache["EUR/USD"] = [
        {'time': 1697990400, 'open': 1.0950, 'high': 1.0960, 'low': 1.0945, 'close': 1.0955, 'volume': 1},
        {'time': 1697990460, 'open': 1.0955, 'high': 1.0965, 'low': 1.0950, 'close': 1.0960, 'volume': 1},
    ]
    interceptor.quotes_cache["USD/JPY (OTC)"] = 144.52
    
    # Test get_candles
    candles = interceptor.get_candles("EUR/USD")
    if candles and len(candles) == 2:
        print("✅ PASS: get_candles returns correct data")
    else:
        print("❌ FAIL: get_candles returned incorrect data")
        all_passed = False
    
    # Test get_quote
    quote = interceptor.get_quote("USD/JPY (OTC)")
    if quote and quote == 144.52:
        print("✅ PASS: get_quote returns correct data")
    else:
        print("❌ FAIL: get_quote returned incorrect data")
        all_passed = False
    
    # Test get_cached_assets
    assets = interceptor.get_cached_assets()
    if "EUR/USD" in assets and "USD/JPY (OTC)" in assets:
        print(f"✅ PASS: get_cached_assets returns {len(assets)} assets")
    else:
        print(f"❌ FAIL: get_cached_assets missing expected assets. Got: {assets}")
        all_passed = False
    
    return all_passed


def test_quote_detection():
    """Test automatic quote/price updates"""
    print("\n" + "="*70)
    print("TEST 4: Quote/Price Detection")
    print("="*70)
    
    interceptor = DataInterceptor()
    all_passed = True
    
    # Test quote stream format [asset, timestamp, price, direction]
    test_data = ["USD/BRL_otc", 1697990400, 5.2345, 1]
    interceptor._process_quotes_stream(test_data)
    
    # Check if price was captured
    if "USD/BRL (OTC)" in interceptor.quotes_cache:
        price = interceptor.quotes_cache["USD/BRL (OTC)"]
        if price == 5.2345:
            print(f"✅ PASS: Quote stream detected and price cached: {price}")
        else:
            print(f"❌ FAIL: Price incorrect. Got {price}, expected 5.2345")
            all_passed = False
    else:
        print(f"❌ FAIL: Asset not in quotes cache. Available: {list(interceptor.quotes_cache.keys())}")
        all_passed = False
    
    # Check if candle was created
    if "USD/BRL (OTC)" in interceptor.candles_cache:
        candles = interceptor.candles_cache["USD/BRL (OTC)"]
        if candles and candles[-1]['close'] == 5.2345:
            print(f"✅ PASS: Candle created from quote: {len(candles)} candle(s)")
        else:
            print(f"❌ FAIL: Candle data incorrect")
            all_passed = False
    else:
        print(f"❌ FAIL: Candles not cached")
        all_passed = False
    
    return all_passed


def test_static_method():
    """Test that static method works correctly"""
    print("\n" + "="*70)
    print("TEST 5: Static Method Functionality")
    print("="*70)
    
    try:
        # Test calling static method on class
        result1 = DataInterceptor.normalize_asset_name("EUR/USD_otc")
        if result1 == "EUR/USD (OTC)":
            print("✅ PASS: Static method works on class")
        else:
            print(f"❌ FAIL: Static method returned {result1}")
            return False
        
        # Test calling static method on instance
        interceptor = DataInterceptor()
        result2 = interceptor.normalize_asset_name("GBP/USD-otc")
        if result2 == "GBP/USD (OTC)":
            print("✅ PASS: Static method works on instance")
            return True
        else:
            print(f"❌ FAIL: Static method returned {result2}")
            return False
            
    except Exception as e:
        print(f"❌ FAIL: Static method error: {e}")
        return False


def main():
    """Run all tests"""
    print("\n" + "#"*70)
    print("# WEBSOCKET DATA CAPTURE FIX - VERIFICATION TEST SUITE")
    print("#"*70)
    
    results = {
        "Normalize Asset Names": test_normalize_asset_names(),
        "Frame Parsing": test_frame_parsing(),
        "Data Retrieval": test_data_retrieval(),
        "Quote Detection": test_quote_detection(),
        "Static Method": test_static_method(),
    }
    
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)
    
    for test_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status}: {test_name}")
    
    all_passed = all(results.values())
    
    print("\n" + "="*70)
    if all_passed:
        print("✅ ALL TESTS PASSED - WEBSOCKET FIX IS WORKING CORRECTLY!")
    else:
        print("❌ SOME TESTS FAILED - PLEASE REVIEW ERRORS ABOVE")
    print("="*70 + "\n")
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())