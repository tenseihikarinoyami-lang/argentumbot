"""
Quick Verification Script - Tests all fixes and new features
"""

import sys
from datetime import datetime
from logger_config import setup_logger

logger = setup_logger(__name__)

print("\n" + "="*70)
print("🔍 QUICK VERIFICATION SCRIPT - Testing All Fixes")
print("="*70 + "\n")

tests_passed = 0
tests_failed = 0

# Test 1: Real-Time Monitor Fix
print("[TEST 1] Verifying Real-Time Monitor Fix...")
try:
    from real_time_monitor import RealTimeMonitor
    
    # Check that last_update_time is properly typed
    import inspect
    source = inspect.getsource(RealTimeMonitor.__init__)
    
    if "Dict[str, float]" in source:
        print("✅ PASS: last_update_time is now Dict[str, float]")
        tests_passed += 1
    else:
        print("❌ FAIL: Type annotation not updated")
        tests_failed += 1
        
except Exception as e:
    print(f"❌ FAIL: {e}")
    tests_failed += 1

# Test 2: Asset Analyzer Visual
print("\n[TEST 2] Verifying Asset Analyzer Visual...")
try:
    from asset_analyzer_visual import AssetAnalyzerVisual
    
    if hasattr(AssetAnalyzerVisual, 'search_asset_manual'):
        print("✅ PASS: search_asset_manual method exists")
        tests_passed += 1
    else:
        print("❌ FAIL: search_asset_manual method not found")
        tests_failed += 1
        
    if hasattr(AssetAnalyzerVisual, 'analyze_multiple_assets'):
        print("✅ PASS: analyze_multiple_assets method exists")
        tests_passed += 1
    else:
        print("❌ FAIL: analyze_multiple_assets method not found")
        tests_failed += 1
        
    if hasattr(AssetAnalyzerVisual, 'generate_html_report'):
        print("✅ PASS: generate_html_report method exists")
        tests_passed += 1
    else:
        print("❌ FAIL: generate_html_report method not found")
        tests_failed += 1
        
except Exception as e:
    print(f"❌ FAIL: {e}")
    tests_failed += 3

# Test 3: Config Loading
print("\n[TEST 3] Verifying Configuration...")
try:
    import json
    with open('config.json', 'r') as f:
        config = json.load(f)
    
    if 'assets' in config and len(config['assets']) > 0:
        print(f"✅ PASS: Config loaded with {len(config['assets'])} assets")
        tests_passed += 1
    else:
        print("❌ FAIL: No assets in config")
        tests_failed += 1
        
except Exception as e:
    print(f"❌ FAIL: {e}")
    tests_failed += 1

# Test 4: All Modules Import
print("\n[TEST 4] Verifying Module Imports...")
try:
    from broker_capture import BrokerCapture
    print("✅ PASS: BrokerCapture imports")
    tests_passed += 1
except Exception as e:
    print(f"❌ FAIL: BrokerCapture - {e}")
    tests_failed += 1

try:
    from signal_generator import SignalGenerator
    print("✅ PASS: SignalGenerator imports")
    tests_passed += 1
except Exception as e:
    print(f"❌ FAIL: SignalGenerator - {e}")
    tests_failed += 1

try:
    from data_cache_manager import DataCacheManager
    print("✅ PASS: DataCacheManager imports")
    tests_passed += 1
except Exception as e:
    print(f"❌ FAIL: DataCacheManager - {e}")
    tests_failed += 1

try:
    from signal_async_processor import SignalAsyncProcessor
    print("✅ PASS: SignalAsyncProcessor imports")
    tests_passed += 1
except Exception as e:
    print(f"❌ FAIL: SignalAsyncProcessor - {e}")
    tests_failed += 1

try:
    from indicators_optimizer import IndicatorsOptimizer
    print("✅ PASS: IndicatorsOptimizer imports")
    tests_passed += 1
except Exception as e:
    print(f"❌ FAIL: IndicatorsOptimizer - {e}")
    tests_failed += 1

# Test 5: Main Bot Imports
print("\n[TEST 5] Verifying Main Bot...")
try:
    from main import TradingBot
    print("✅ PASS: TradingBot imports")
    tests_passed += 1
except Exception as e:
    print(f"❌ FAIL: TradingBot - {e}")
    tests_failed += 1

# Summary
print("\n" + "="*70)
print("📊 TEST SUMMARY")
print("="*70)
print(f"✅ Passed: {tests_passed}")
print(f"❌ Failed: {tests_failed}")
print(f"📈 Success Rate: {(tests_passed / (tests_passed + tests_failed) * 100) if (tests_passed + tests_failed) > 0 else 0:.1f}%")

if tests_failed == 0:
    print("\n🎉 ALL TESTS PASSED! System is ready.")
    print("\n📋 Next Steps:")
    print("   1. Start the bot: python main.py")
    print("   2. Analyze assets: python asset_analyzer_visual.py")
    print("   3. View report: Open asset_analysis_report.html")
    sys.exit(0)
else:
    print(f"\n⚠️  {tests_failed} test(s) failed. Please review errors above.")
    sys.exit(1)