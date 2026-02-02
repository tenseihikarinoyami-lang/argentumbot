#!/usr/bin/env python3
"""
Test script to verify asset name variant matching fix
"""

import sys
sys.path.insert(0, r'c:\Users\usuario\Documents\2')

from data_interceptor import WebSocketInterceptor

def test_variant_generation():
    """Test that all expected variants are generated"""
    
    # Test case: USD/JPY from config
    asset = "USD/JPY"
    normalized_asset = WebSocketInterceptor.normalize_asset_name(asset)
    
    print(f"Testing asset: {asset}")
    print(f"Normalized: {normalized_asset}")
    print()
    
    # Simulate variant generation (same logic from broker_capture.py)
    variants_to_try = set()
    
    # Extract base currency pair without OTC
    base_asset = normalized_asset.replace(" (OTC)", "")
    base_noslash = base_asset.replace("/", "")
    
    # 1. Exact normalized match (with case variations)
    variants_to_try.add(normalized_asset)
    variants_to_try.add(normalized_asset.lower())
    variants_to_try.add(normalized_asset.upper())
    
    # 2. Base asset (no OTC) with case variations
    variants_to_try.add(base_asset)
    variants_to_try.add(base_asset.lower())
    variants_to_try.add(base_asset.upper())
    
    # 3. With OTC suffix - all format combinations
    # a) underscore + otc (e.g., "USDJPY_otc", "usdjpy_otc")
    variants_to_try.add(f"{base_noslash}_otc")
    variants_to_try.add(f"{base_noslash.lower()}_otc")
    variants_to_try.add(f"{base_noslash.upper()}_otc")
    
    # b) slash + underscore + otc (e.g., "USD_JPY_otc", "usd_jpy_otc")
    base_with_underscore = base_asset.replace("/", "_")
    variants_to_try.add(f"{base_with_underscore}_otc")
    variants_to_try.add(f"{base_with_underscore.lower()}_otc")
    variants_to_try.add(f"{base_with_underscore.upper()}_otc")
    
    # c) slash + otc (e.g., "USD/JPY_otc", "usd/jpy_otc")
    variants_to_try.add(f"{base_asset}_otc")
    variants_to_try.add(f"{base_asset.lower()}_otc")
    variants_to_try.add(f"{base_asset.upper()}_otc")
    
    # 4. With (OTC) format - all variations
    otc_format = f"{base_asset} (OTC)"
    variants_to_try.add(otc_format)
    variants_to_try.add(otc_format.lower())
    variants_to_try.add(otc_format.upper())
    
    # 5. Original asset format variants
    variants_to_try.add(asset)
    variants_to_try.add(asset.lower())
    variants_to_try.add(asset.upper())
    
    print(f"Generated {len(variants_to_try)} unique variants:")
    for v in sorted(variants_to_try):
        print(f"  - {v}")
    print()
    
    # The WebSocket stores as "usdjpy_otc" - check if it's in variants
    websocket_key = "usdjpy_otc"
    if websocket_key in variants_to_try:
        print(f"✅ WebSocket key '{websocket_key}' FOUND in variants")
    else:
        print(f"❌ WebSocket key '{websocket_key}' NOT FOUND in variants")
    
    # Also check case-insensitive matching
    variants_lower = {v.lower() for v in variants_to_try}
    if websocket_key.lower() in variants_lower:
        print(f"✅ WebSocket key '{websocket_key}' (case-insensitive) FOUND in variants")
    else:
        print(f"❌ WebSocket key '{websocket_key}' (case-insensitive) NOT FOUND in variants")
    
    print()
    print("=" * 60)
    
    # Test with OTC asset
    asset2 = "USD/BRL (OTC)"
    normalized_asset2 = WebSocketInterceptor.normalize_asset_name(asset2)
    print(f"\nTesting asset: {asset2}")
    print(f"Normalized: {normalized_asset2}")

if __name__ == "__main__":
    test_variant_generation()