#!/usr/bin/env python3
"""
Test Script: Verify All Operation Modes Execute Correctly
Tests MONITOR, SEMI_AUTO, AUTO, and HYBRID modes
"""

import sys
import os
import json
import time
import requests
import threading
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from logger_config import setup_logger
from operation_modes import OperationMode

logger = setup_logger(__name__)

class ModeTestRunner:
    """Test runner for operation modes"""
    
    def __init__(self, base_url="http://localhost:5000"):
        self.base_url = base_url
        self.results = {}
        self.test_modes = [
            ("MONITOR", "Modo Monitor: Solo visualización sin trading automático"),
            ("SEMI_AUTO", "Modo Semi-Automático: Requiere confirmación antes de ejecutar"),
            ("AUTO", "Modo Automático: Ejecución completamente automatizada"),
            ("HYBRID", "Modo Híbrido: Combinación de automático y manual")
        ]
    
    def _wait_for_api(self, timeout=30):
        """Wait for API to be available"""
        start = time.time()
        while time.time() - start < timeout:
            try:
                response = requests.get(f"{self.base_url}/api/signals", timeout=2)
                if response.status_code == 200:
                    logger.info("✅ API is available")
                    return True
            except requests.exceptions.RequestException:
                pass
            
            time.sleep(1)
        
        logger.error("❌ API not available after timeout")
        return False
    
    def test_api_availability(self) -> bool:
        """Test if API is responding"""
        logger.info("\n" + "="*80)
        logger.info("TEST 1: API AVAILABILITY")
        logger.info("="*80)
        
        try:
            response = requests.get(f"{self.base_url}/api/status", timeout=5)
            if response.status_code == 200:
                logger.info("✅ API /api/status: OK")
                self.results['api_availability'] = True
                return True
            else:
                logger.error(f"❌ API returned status {response.status_code}")
                self.results['api_availability'] = False
                return False
        except Exception as e:
            logger.error(f"❌ API connection failed: {e}")
            self.results['api_availability'] = False
            return False
    
    def test_get_current_mode(self) -> bool:
        """Test getting current operation mode"""
        logger.info("\n" + "="*80)
        logger.info("TEST 2: GET CURRENT MODE")
        logger.info("="*80)
        
        try:
            response = requests.get(f"{self.base_url}/api/mode", timeout=5)
            if response.status_code == 200:
                data = response.json()
                current_mode = data.get('current_mode', 'unknown')
                logger.info(f"✅ Current mode: {current_mode}")
                self.results['current_mode'] = current_mode
                return True
            else:
                logger.error(f"❌ Failed to get mode: {response.status_code}")
                self.results['current_mode'] = None
                return False
        except Exception as e:
            logger.error(f"❌ Error getting mode: {e}")
            self.results['current_mode'] = None
            return False
    
    def test_mode_switch(self, mode: str) -> bool:
        """Test switching to a specific mode"""
        logger.info(f"\n--- Testing mode switch: {mode} ---")
        
        try:
            payload = {
                "mode": mode,
                "capital": 1000,
                "max_risk_per_trade": 0.02,
                "confidence_threshold": 0.70
            }
            
            response = requests.post(
                f"{self.base_url}/api/mode",
                json=payload,
                timeout=5
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('status') == 'success':
                    logger.info(f"✅ Mode switched to {mode}")
                    time.sleep(1)  # Let the mode settle
                    return True
                else:
                    logger.error(f"❌ Mode switch failed: {data.get('message')}")
                    return False
            else:
                logger.error(f"❌ API returned status {response.status_code}")
                return False
        
        except Exception as e:
            logger.error(f"❌ Error switching mode: {e}")
            return False
    
    def test_all_modes(self) -> dict:
        """Test switching to all modes"""
        logger.info("\n" + "="*80)
        logger.info("TEST 3: MODE SWITCHING (ALL MODES)")
        logger.info("="*80)
        
        mode_results = {}
        
        for mode_name, mode_desc in self.test_modes:
            logger.info(f"\n📌 {mode_desc}")
            success = self.test_mode_switch(mode_name)
            mode_results[mode_name] = success
            
            # Verify the mode was actually switched
            if success:
                current = self._verify_mode(mode_name)
                mode_results[f"{mode_name}_verified"] = current
                if current:
                    logger.info(f"✅ Mode {mode_name} verified")
                else:
                    logger.warning(f"⚠️ Mode {mode_name} not verified")
        
        self.results['modes'] = mode_results
        return mode_results
    
    def _verify_mode(self, expected_mode: str) -> bool:
        """Verify that the current mode matches expected"""
        try:
            response = requests.get(f"{self.base_url}/api/mode", timeout=5)
            if response.status_code == 200:
                data = response.json()
                current = data.get('current_mode', '').upper()
                expected = expected_mode.upper()
                return current == expected
            return False
        except:
            return False
    
    def test_signals_endpoint(self) -> bool:
        """Test signals endpoint"""
        logger.info("\n" + "="*80)
        logger.info("TEST 4: SIGNALS ENDPOINT")
        logger.info("="*80)
        
        try:
            response = requests.get(f"{self.base_url}/api/signals", timeout=5)
            if response.status_code == 200:
                data = response.json()
                signal_count = len(data.get('signals', []))
                logger.info(f"✅ Signals endpoint OK ({signal_count} signals)")
                self.results['signals_count'] = signal_count
                return True
            else:
                logger.error(f"❌ Signals endpoint failed: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"❌ Error fetching signals: {e}")
            return False
    
    def test_statistics_endpoint(self) -> bool:
        """Test statistics endpoint"""
        logger.info("\n" + "="*80)
        logger.info("TEST 5: STATISTICS ENDPOINT")
        logger.info("="*80)
        
        try:
            response = requests.get(f"{self.base_url}/api/statistics", timeout=5)
            if response.status_code == 200:
                data = response.json()
                logger.info(f"✅ Statistics endpoint OK")
                logger.info(f"   - Total signals: {data.get('total', 0)}")
                logger.info(f"   - Wins: {data.get('wins', 0)}")
                logger.info(f"   - Losses: {data.get('losses', 0)}")
                self.results['statistics'] = data
                return True
            else:
                logger.error(f"❌ Statistics endpoint failed: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"❌ Error fetching statistics: {e}")
            return False
    
    def test_dashboard_load(self) -> bool:
        """Test if dashboard HTML loads"""
        logger.info("\n" + "="*80)
        logger.info("TEST 6: DASHBOARD LOADING")
        logger.info("="*80)
        
        try:
            response = requests.get(f"{self.base_url}/", timeout=5)
            if response.status_code == 200:
                html = response.text
                
                # Check for key dashboard elements
                checks = {
                    'Contains ARGENTUM': 'ARGENTUM' in html,
                    'Contains mode buttons': 'MONITOR' in html or 'mode' in html.lower(),
                    'Contains stats': 'signal' in html.lower() or 'stat' in html.lower(),
                }
                
                all_passed = all(checks.values())
                
                for check_name, result in checks.items():
                    status = "✅" if result else "❌"
                    logger.info(f"   {status} {check_name}")
                
                self.results['dashboard_loaded'] = all_passed
                return all_passed
            else:
                logger.error(f"❌ Dashboard failed to load: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"❌ Error loading dashboard: {e}")
            return False
    
    def run_all_tests(self):
        """Run all tests"""
        logger.info("\n\n")
        logger.info("╔" + "="*78 + "╗")
        logger.info("║" + " "*78 + "║")
        logger.info("║" + "  ARGENTUM BOT - OPERATION MODES TEST SUITE".center(78) + "║")
        logger.info("║" + " "*78 + "║")
        logger.info("╚" + "="*78 + "╝")
        
        # Wait for API to be available
        logger.info("\n⏳ Waiting for API to be available...")
        if not self._wait_for_api():
            logger.error("❌ Cannot proceed: API not available")
            return False
        
        # Run tests
        tests = [
            ("API Availability", self.test_api_availability),
            ("Get Current Mode", self.test_get_current_mode),
            ("Dashboard Loading", self.test_dashboard_load),
            ("Signals Endpoint", self.test_signals_endpoint),
            ("Statistics Endpoint", self.test_statistics_endpoint),
            ("Mode Switching", lambda: self.test_all_modes()),
        ]
        
        passed = 0
        failed = 0
        
        for test_name, test_func in tests:
            try:
                result = test_func()
                if result:
                    passed += 1
                else:
                    failed += 1
            except Exception as e:
                logger.error(f"❌ Test '{test_name}' crashed: {e}")
                failed += 1
            
            time.sleep(0.5)  # Small delay between tests
        
        # Print summary
        logger.info("\n\n" + "="*80)
        logger.info("TEST SUMMARY")
        logger.info("="*80)
        logger.info(f"✅ Passed: {passed}/{passed + failed}")
        logger.info(f"❌ Failed: {failed}/{passed + failed}")
        
        if failed == 0:
            logger.info("\n🎉 ALL TESTS PASSED! Bot is ready for production.")
        else:
            logger.warning(f"\n⚠️  {failed} test(s) failed. Review logs above.")
        
        logger.info("="*80 + "\n")
        
        return failed == 0


def main():
    """Main entry point"""
    tester = ModeTestRunner()
    success = tester.run_all_tests()
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
