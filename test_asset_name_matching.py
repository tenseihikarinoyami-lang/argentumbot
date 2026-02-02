#!/usr/bin/env python3
"""Test asset name variant matching"""

def normalize_asset_name(asset: str) -> str:
    """From data_interceptor.py"""
    if not asset:
        return asset
    
    import re
    asset = asset.strip()
    
    asset_lower = asset.lower()
    base = asset
    has_otc = False
    
    if "_otc" in asset_lower or "-otc" in asset_lower:
        has_otc = True
        base = re.sub(r'[_-]otc$', '', asset, flags=re.IGNORECASE).strip()
    elif asset_lower.endswith('(otc)'):
        has_otc = True
        base = re.sub(r'\s*\(otc\)$', '', asset, flags=re.IGNORECASE).strip()
    
    base = base.upper()
    
    if '/' not in base and len(base) in [6, 7, 8]:
        if len(base) == 6:
            base = f"{base[:3]}/{base[3:]}"
        elif len(base) == 7:
            base = f"{base[:3]}/{base[3:]}"
        elif len(base) == 8:
            base = f"{base[:4]}/{base[4:]}"
    
    if has_otc:
        return f"{base} (OTC)"
    else:
        return base

def generate_variants(asset):
    """From broker_capture.py _get_current_price_async"""
    normalized_asset = normalize_asset_name(asset)
    
    variants_to_try = set()
    
    # 1. Exact normalized match
    variants_to_try.add(normalized_asset)
    
    # 2. Variants with (OTC)
    if "(OTC)" not in normalized_asset:
        variants_to_try.add(f"{normalized_asset} (OTC)")
        variants_to_try.add(normalized_asset.replace("/", "").replace(" ", "") + "_otc")
        variants_to_try.add(normalized_asset.replace("/", "_").lower() + "_otc")
        variants_to_try.add(normalized_asset.lower() + "_otc")
    else:
        base = normalized_asset.replace(" (OTC)", "")
        variants_to_try.add(base)
        variants_to_try.add(base.replace("/", "").lower() + "_otc")
        variants_to_try.add(base.lower() + "_otc")
    
    # 3. Original asset format variants
    variants_to_try.add(asset)
    variants_to_try.add(asset.lower())
    variants_to_try.add(asset.replace(" (OTC)", "_otc").lower())
    variants_to_try.add(asset.replace(" (OTC)", "_otc").replace("/", "").lower())
    
    return sorted(variants_to_try)

# Test cases
print("=" * 60)
print("TESTING: When signal generator asks for asset from config.json")
print("=" * 60)

test_cases = [
    ("USD/JPY", "USDJPY_otc"),  # Config: USD/JPY, WebSocket stores: USDJPY_otc
    ("USD/JPY", "USD/JPY (OTC)"),  # Or stores: USD/JPY (OTC)
    ("EUR/USD", "EURUSD_otc"),
    ("GBP/USD", "gbpusd_otc"),
]

for asset_requested, websocket_key in test_cases:
    print(f"\n📝 Signal generator asks for: '{asset_requested}'")
    print(f"   WebSocket stored key: '{websocket_key}'")
    
    variants = generate_variants(asset_requested)
    print(f"   Variants we'll try ({len(variants)}):")
    for v in variants:
        marker = "✅ MATCH!" if v == websocket_key else ""
        print(f"      - {v!r} {marker}")
    
    if websocket_key in variants:
        print(f"   ✅ SUCCESS: Will find the data!")
    else:
        print(f"   ❌ FAIL: Won't find the data!")

print("\n" + "=" * 60)
print("NORMALIZATION TEST")
print("=" * 60)

inputs = ["USDJPY_otc", "USD/JPY-OTC", "USD/JPY (OTC)", "USDJPY"]
for inp in inputs:
    normalized = normalize_asset_name(inp)
    print(f"{inp!r:25} → {normalized!r}")