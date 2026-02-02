#!/usr/bin/env python3
"""
Test script to verify asset name normalization fix in WebSocketInterceptor
"""

import json
import sys
sys.path.insert(0, r'c:\Users\usuario\Documents\2')

from data_interceptor import WebSocketInterceptor
from datetime import datetime

def test_normalize_asset_name():
    """Test asset name normalization"""
    print("\n" + "="*60)
    print("TEST 1: Asset Name Normalization")
    print("="*60)
    
    test_cases = [
        ("USD/BRL_otc", "USD/BRL (OTC)"),
        ("USD/BRL-otc", "USD/BRL (OTC)"),
        ("EUR/USD", "EUR/USD"),
        ("GBP/USD (OTC)", "GBP/USD (OTC)"),
        ("NZD/CHF_OTC", "NZD/CHF (OTC)"),  # Case insensitive
        ("AUD/USD", "AUD/USD"),
        (None, None),
    ]
    
    for input_asset, expected in test_cases:
        result = WebSocketInterceptor.normalize_asset_name(input_asset)
        status = "✅" if result == expected else "❌"
        print(f"{status} normalize_asset_name('{input_asset}') = '{result}' (expected: '{expected}')")
        if result != expected:
            print(f"   MISMATCH!")

def test_data_storage_and_retrieval():
    """Test that data is stored with normalized names and retrieved correctly"""
    print("\n" + "="*60)
    print("TEST 2: Data Storage & Retrieval with Normalized Names")
    print("="*60)
    
    interceptor = WebSocketInterceptor()
    
    # Simular recepción de datos con nombre _otc
    print("\n[STEP 1] Simulando recepción de WebSocket data con 'USD/BRL_otc'...")
    
    # Simular quote stream con formato no normalizado
    quote_payload = ["USD/BRL_otc", 1667000000, 5.35, 0]
    interceptor._process_quotes_stream(quote_payload)
    
    # Verificar que se almacenó bajo el nombre normalizado
    print(f"   Datos en quotes_cache: {list(interceptor.quotes_cache.keys())}")
    print(f"   Datos en candles_cache: {list(interceptor.candles_cache.keys())}")
    
    # Ahora intentar recuperar usando diferentes formatos
    print("\n[STEP 2] Intentando recuperar datos usando diferentes formatos...")
    
    test_formats = [
        "USD/BRL_otc",      # Original format
        "USD/BRL (OTC)",    # Normalized format
        "USD/BRL-otc",      # Alternative format
    ]
    
    for asset_query in test_formats:
        candles = interceptor.get_candles(asset_query)
        price = interceptor.get_price(asset_query)
        has_fresh = interceptor.has_fresh_data(asset_query)
        
        status = "✅" if (candles or price is not None) else "❌"
        print(f"{status} Query '{asset_query}':")
        print(f"     Candles found: {len(candles) if candles else 0}")
        print(f"     Price: {price}")
        print(f"     Has fresh data: {has_fresh}")

def test_multiple_assets():
    """Test with multiple assets in different formats"""
    print("\n" + "="*60)
    print("TEST 3: Multiple Assets with Mixed Formats")
    print("="*60)
    
    interceptor = WebSocketInterceptor()
    
    # Simular datos llegando en diferentes formatos
    test_data = [
        (["EUR/USD", 1667000000, 0.98, 0], "EUR/USD"),        # Already normalized
        (["GBP/USD_otc", 1667000001, 1.20, 0], "GBP/USD (OTC)"), # _otc format
        (["AUD/USD-otc", 1667000002, 0.65, 0], "AUD/USD (OTC)"), # -otc format
    ]
    
    print("\n[STEP 1] Processing incoming WebSocket data...")
    for payload, expected_normalized in test_data:
        print(f"   Processing: {payload[0]}...")
        interceptor._process_quotes_stream(payload)
    
    print(f"\n[STEP 2] Cache status after processing:")
    print(f"   Assets in cache: {list(interceptor.quotes_cache.keys())}")
    
    print(f"\n[STEP 3] Testing retrieval with non-normalized names...")
    retrieval_tests = [
        "EUR/USD",
        "GBP/USD_otc",      # Should find GBP/USD (OTC)
        "GBP/USD-otc",      # Should find GBP/USD (OTC)
        "GBP/USD (OTC)",    # Should find GBP/USD (OTC)
        "AUD/USD-otc",      # Should find AUD/USD (OTC)
        "AUD/USD_otc",      # Should find AUD/USD (OTC)
    ]
    
    for asset_query in retrieval_tests:
        price = interceptor.get_price(asset_query)
        status = "✅" if price is not None else "❌"
        print(f"{status} Query '{asset_query}': Price = {price}")

def test_candles_creation():
    """Test that candles are properly created and cached"""
    print("\n" + "="*60)
    print("TEST 4: Candles Creation & Caching")
    print("="*60)
    
    interceptor = WebSocketInterceptor()
    
    # Simular múltiples quotes para crear candles
    print("\n[STEP 1] Processing multiple quote updates...")
    quotes = [
        ["USD/CAD_otc", 1667000000, 1.35, 0],
        ["USD/CAD_otc", 1667000010, 1.36, 0],
        ["USD/CAD_otc", 1667000020, 1.355, 0],
    ]
    
    for quote in quotes:
        print(f"   Quote: {quote[0]} @ {quote[2]}")
        interceptor._process_quotes_stream(quote)
    
    print(f"\n[STEP 2] Checking cached candles...")
    print(f"   Assets with candles: {list(interceptor.candles_cache.keys())}")
    
    # Retrieve using different format
    candles = interceptor.get_candles("USD/CAD_otc")
    print(f"\n[STEP 3] Retrieved candles for 'USD/CAD_otc':")
    print(f"   Total candles: {len(candles)}")
    
    if candles:
        for i, candle in enumerate(candles):
            print(f"   Candle {i+1}: open={candle['open']}, close={candle['close']}")

def test_debug_status():
    """Test debug status report"""
    print("\n" + "="*60)
    print("TEST 5: Debug Status Report")
    print("="*60)
    
    interceptor = WebSocketInterceptor()
    
    # Add some data
    interceptor._process_quotes_stream(["CHF/JPY_otc", 1667000000, 150.25, 0])
    interceptor._process_quotes_stream(["CHF/JPY_otc", 1667000010, 150.30, 0])
    
    debug = interceptor.get_debug_status()
    
    print(f"\nDebug Status:")
    print(f"   Message count: {debug['message_count']}")
    print(f"   Cached assets: {debug['cached_assets']}")
    print(f"   Cached quotes: {debug['cached_quotes']}")
    print(f"   Candles per asset: {debug['cached_candles_count']}")

if __name__ == "__main__":
    print("\n" + "🔧"*30)
    print("ASSET NAME NORMALIZATION FIX - VERIFICATION TESTS")
    print("🔧"*30)
    
    try:
        test_normalize_asset_name()
        test_data_storage_and_retrieval()
        test_multiple_assets()
        test_candles_creation()
        test_debug_status()
        
        print("\n" + "="*60)
        print("✅ ALL TESTS COMPLETED")
        print("="*60)
        
    except Exception as e:
        print(f"\n❌ TEST ERROR: {e}")
        import traceback
        traceback.print_exc()