"""
Test Script - Diagnóstico del Cambio de Modo en la Interfaz Web

Este script prueba el endpoint de cambio de modo y genera logs detallados
para diagnosticar problemas.
"""

import requests
import json
import time

def test_mode_switch(base_url="http://localhost:5000", mode="AUTO", capital=1000, risk=1.0):
    """Test mode switching endpoint"""
    
    print("\n" + "="*80)
    print(f"TESTING MODE SWITCH: {mode}")
    print("="*80)
    
    url = f"{base_url}/api/set_mode"
    
    # Build payload based on mode
    payload = {"mode": mode}
    
    if mode in ["AUTO", "HYBRID"]:
        payload["capital"] = capital
        payload["risk_per_trade"] = risk / 100  # Convert percentage to decimal
        if mode == "HYBRID":
            payload["confidence_threshold"] = 0.70
    elif mode == "SEMI_AUTO":
        payload["asset"] = "EURUSD"
    
    print(f"\nPOST {url}")
    print(f"Payload: {json.dumps(payload, indent=2)}")
    
    try:
        response = requests.post(
            url,
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        print(f"\nStatus Code: {response.status_code}")
        print(f"Response Headers: {dict(response.headers)}")
        
        try:
            data = response.json()
            print(f"Response Body:\n{json.dumps(data, indent=2)}")
        except:
            print(f"Response Body (raw): {response.text}")
        
        if response.status_code == 200 and data.get('status') == 'success':
            print(f"\n✅ SUCCESS: Mode switch to {mode} worked!")
            return True
        else:
            print(f"\n❌ FAILED: {data.get('message', 'Unknown error')}")
            return False
            
    except requests.exceptions.ConnectionError:
        print(f"\n❌ CONNECTION ERROR: Could not connect to {base_url}")
        print("Make sure the bot is running and the web server is accessible")
        return False
    except Exception as e:
        print(f"\n❌ ERROR: {type(e).__name__}: {e}")
        return False

def test_all_modes(base_url="http://localhost:5000"):
    """Test all operation modes"""
    
    print("\n" + "="*80)
    print("MODE SWITCH COMPREHENSIVE TEST")
    print("="*80)
    print(f"Base URL: {base_url}")
    print(f"Testing at: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    
    results = {}
    
    # Test MONITOR (simplest mode)
    print("\n--- TEST 1: MONITOR Mode ---")
    results['MONITOR'] = test_mode_switch(base_url, "MONITOR")
    time.sleep(1)
    
    # Test SEMI_AUTO
    print("\n--- TEST 2: SEMI_AUTO Mode ---")
    results['SEMI_AUTO'] = test_mode_switch(base_url, "SEMI_AUTO")
    time.sleep(1)
    
    # Test AUTO
    print("\n--- TEST 3: AUTO Mode ---")
    results['AUTO'] = test_mode_switch(base_url, "AUTO", capital=1000, risk=1.0)
    time.sleep(1)
    
    # Test HYBRID
    print("\n--- TEST 4: HYBRID Mode ---")
    results['HYBRID'] = test_mode_switch(base_url, "HYBRID", capital=1000, risk=1.0)
    time.sleep(1)
    
    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    
    for mode, success in results.items():
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{mode:15} : {status}")
    
    total_passed = sum(1 for v in results.values() if v)
    total_tests = len(results)
    print(f"\nTotal: {total_passed}/{total_tests} tests passed")
    
    if total_passed == total_tests:
        print("\n🎉 ALL TESTS PASSED!")
    else:
        print(f"\n⚠️  {total_tests - total_passed} test(s) failed")

if __name__ == "__main__":
    import sys
    
    # Get base URL from command line or use default
    base_url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:5000"
    
    test_all_modes(base_url)
    
    print("\n" + "="*80)
    print("NEXT STEPS IF TESTS FAIL:")
    print("="*80)
    print("1. Check bot logs for error messages")
    print("2. Verify bot is running: python main.py")
    print("3. Check web server is accessible: curl http://localhost:5000/")
    print("4. Review this script's output for specific error messages")
    print("5. Check phase1_integration.py and operation_modes.py for issues")
