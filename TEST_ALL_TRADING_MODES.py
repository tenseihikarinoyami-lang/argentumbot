"""
Test Script - Todos los Modos de Trading
Prueba los 3 modos del dashboard_pro_modes.html
"""

import requests
import json
import time
import sys

def test_mode(mode_name, base_url="http://localhost:5000"):
    """Test a specific trading mode"""
    
    print(f"\n{'='*80}")
    print(f"TESTING MODE: {mode_name.upper()}")
    print('='*80)
    
    url = f"{base_url}/api/mode"
    payload = {
        "mode": mode_name,
        "action": "start"
    }
    
    print(f"POST {url}")
    print(f"Payload: {json.dumps(payload, indent=2)}")
    
    try:
        response = requests.post(
            url,
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        print(f"\nStatus Code: {response.status_code}")
        
        try:
            data = response.json()
            print(f"Response: {json.dumps(data, indent=2)}")
            
            if response.status_code == 200 and data.get('status') == 'success':
                print(f"\n✅ SUCCESS: {mode_name} mode activated!")
                return True
            else:
                print(f"\n❌ FAILED: {data.get('message', 'Unknown error')}")
                return False
        except:
            print(f"Response (raw): {response.text}")
            return False
            
    except requests.exceptions.ConnectionError:
        print(f"\n❌ CONNECTION ERROR")
        print("Make sure bot is running: python main.py")
        return False
    except Exception as e:
        print(f"\n❌ ERROR: {type(e).__name__}: {e}")
        return False

def test_all_modes(base_url="http://localhost:5000"):
    """Test all trading modes"""
    
    print("\n" + "="*80)
    print("COMPREHENSIVE TRADING MODES TEST")
    print("="*80)
    print(f"Base URL: {base_url}")
    print(f"Testing at: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    
    modes = [
        'aggressive',   # Maps to AUTO
        'conservative', # Maps to SEMI_AUTO
        'learning'      # Maps to MONITOR
    ]
    
    results = {}
    
    for mode in modes:
        results[mode] = test_mode(mode, base_url)
        time.sleep(1)  # Wait between requests
    
    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    print("\nMode Results:")
    
    for mode, success in results.items():
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"  {mode:15} : {status}")
    
    total_passed = sum(1 for v in results.values() if v)
    total_tests = len(results)
    print(f"\nTotal: {total_passed}/{total_tests} tests passed")
    
    if total_passed == total_tests:
        print("\n🎉 ALL TESTS PASSED!")
        return True
    else:
        print(f"\n⚠️  {total_tests - total_passed} test(s) failed")
        return False

def test_mode_with_logs(mode_name, base_url="http://localhost:5000"):
    """Test mode and show what to expect in logs"""
    
    print(f"\n{'='*80}")
    print(f"TESTING {mode_name.upper()} WITH LOG EXPECTATIONS")
    print('='*80)
    
    print(f"\nExpected logs when testing '{mode_name}' mode:")
    
    mode_expectations = {
        'aggressive': {
            'mapped_to': 'AUTO',
            'expected_logs': [
                '[API-MODE] Received request: mode=aggressive, action=start',
                '[API-MODE] Received aggressive mode request, mapping to AUTO',
                '[API-MODE] AUTO mode params: capital=1000, risk_per_trade=0.02',
                '[API-MODE] Calling set_operation_mode(AUTO, ...)',
                '[PHASE1] Setting operation mode: AUTO',
                '[PHASE1] Successfully set mode to AUTO',
                '[MODE] Successfully switched to aggressive (AUTO) mode'
            ]
        },
        'conservative': {
            'mapped_to': 'SEMI_AUTO',
            'expected_logs': [
                '[API-MODE] Received request: mode=conservative, action=start',
                '[API-MODE] Received conservative mode request, mapping to SEMI_AUTO',
                '[API-MODE] SEMI_AUTO mode asset: EURUSD',
                '[API-MODE] Calling set_operation_mode(SEMI_AUTO, ...)',
                '[PHASE1] Setting operation mode: SEMI_AUTO',
                '[PHASE1] Successfully set mode to SEMI_AUTO',
                '[MODE] Successfully switched to conservative (SEMI_AUTO) mode'
            ]
        },
        'learning': {
            'mapped_to': 'MONITOR',
            'expected_logs': [
                '[API-MODE] Received request: mode=learning, action=start',
                '[API-MODE] Received learning mode request, mapping to MONITOR',
                '[API-MODE] Calling set_operation_mode(MONITOR, ...)',
                '[PHASE1] Setting operation mode: MONITOR',
                '[PHASE1] Successfully set mode to MONITOR',
                '[MODE] Successfully switched to learning (MONITOR) mode'
            ]
        }
    }
    
    if mode_name not in mode_expectations:
        print(f"❌ Unknown mode: {mode_name}")
        return
    
    expectation = mode_expectations[mode_name]
    
    print(f"\nMapped to internal mode: {expectation['mapped_to']}")
    print("\nExpected log sequence:")
    
    for i, log in enumerate(expectation['expected_logs'], 1):
        print(f"  {i}. {log}")
    
    print("\n" + "="*80)
    print("Now running the actual test...")
    print("="*80)
    
    success = test_mode(mode_name)
    
    if success:
        print("\n✅ Test passed! Check bot logs for the expected sequence above.")
    else:
        print("\n❌ Test failed! Review the logs to see what went wrong.")
    
    return success

if __name__ == "__main__":
    base_url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:5000"
    
    # Option to test with detailed log expectations
    if len(sys.argv) > 2 and sys.argv[2] == "--detailed":
        print("\n🔍 DETAILED MODE TEST")
        for mode in ['aggressive', 'conservative', 'learning']:
            test_mode_with_logs(mode, base_url)
    else:
        # Standard comprehensive test
        success = test_all_modes(base_url)
    
    print("\n" + "="*80)
    print("NEXT STEPS IF TESTS FAIL")
    print("="*80)
    print("1. Check bot is running: python main.py")
    print("2. Check web server is accessible: curl http://localhost:5000/")
    print("3. Run with detailed logs: python TEST_ALL_TRADING_MODES.py --detailed")
    print("4. Look for [API-MODE] and [PHASE1] in bot logs")
    print("5. If bot logs don't show [API-MODE], JS isn't sending the request")
    print("")
