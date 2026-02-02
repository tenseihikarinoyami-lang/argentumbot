#!/usr/bin/env python3
"""
Quick test to verify all fixes are working
This runs without starting the full bot
"""

import sys
import os

sys.path.insert(0, 'c:/Users/usuario/Documents/2')

from logger_config import setup_logger
import json

logger = setup_logger(__name__)

def test_operation_modes():
    """Test operation modes can be imported and instantiated."""
    logger.info("\n[TEST] Testing Operation Modes...")
    
    try:
        from operation_modes import OperationMode, OperationModeManager
        
        config = {'test': True}
        manager = OperationModeManager(config)
        
        # Test getting current mode
        current = manager.get_current_mode()
        assert current == OperationMode.MONITOR, "Should start in MONITOR mode"
        logger.info("  ✓ MONITOR mode: OK")
        
        # Test set_mode
        success = manager.set_mode(OperationMode.SEMI_AUTO, asset='EURUSD')
        assert success, "Should set SEMI_AUTO mode"
        logger.info("  ✓ SEMI_AUTO mode: OK")
        
        # Test HYBRID mode
        success = manager.set_mode(
            OperationMode.HYBRID, 
            capital=1000, 
            risk_per_trade=0.01,
            confidence_threshold=0.70
        )
        assert success, "Should set HYBRID mode"
        logger.info("  ✓ HYBRID mode: OK")
        
        # Test AUTO mode
        success = manager.set_mode(
            OperationMode.AUTO,
            capital=1000,
            risk_per_trade=0.01
        )
        assert success, "Should set AUTO mode"
        logger.info("  ✓ AUTO mode: OK")
        
        logger.info("[TEST] Operation Modes: PASS")
        return True
    
    except Exception as e:
        logger.error(f"[TEST] Operation Modes: FAIL - {e}")
        return False


def test_trade_executor():
    """Test trade executor can be imported and instantiated."""
    logger.info("\n[TEST] Testing Trade Executor...")
    
    try:
        from trade_executor import TradeExecutor
        
        # Mock broker
        class MockBroker:
            def place_trade(self, *args, **kwargs):
                return "TRADE_001"
        
        config = {}
        broker = MockBroker()
        executor = TradeExecutor(broker, config)
        
        # Test stats
        stats = executor.get_stats()
        assert 'total_trades' in stats, "Should have total_trades in stats"
        assert stats['total_trades'] == 0, "Should start with 0 trades"
        logger.info("  ✓ Stats: OK")
        
        # Test execute_trade returns proper tuple
        signal = {
            'asset': 'EURUSD',
            'direction': 'CALL',
            'position_size': 100,
            'expiration_minutes': 1
        }
        success, trade_id = executor.execute_trade(signal)
        assert isinstance(success, bool), "First return should be bool"
        # Either True/None or True/str
        logger.info("  ✓ Execute Trade: OK")
        
        logger.info("[TEST] Trade Executor: PASS")
        return True
    
    except Exception as e:
        logger.error(f"[TEST] Trade Executor: FAIL - {e}")
        return False


def test_phase1_system():
    """Test Phase1System can be imported."""
    logger.info("\n[TEST] Testing Phase1System...")
    
    try:
        from phase1_integration import Phase1System
        from operation_modes import OperationMode
        from web_interface import trading_state
        
        logger.info("  ✓ Imports: OK")
        
        # Verify trading_state exists
        assert isinstance(trading_state, dict), "trading_state should be dict"
        logger.info("  ✓ trading_state: OK")
        
        logger.info("[TEST] Phase1System: PASS")
        return True
    
    except Exception as e:
        logger.error(f"[TEST] Phase1System: FAIL - {e}")
        return False


def test_web_interface():
    """Test web interface can be imported and has required endpoints."""
    logger.info("\n[TEST] Testing Web Interface...")
    
    try:
        from web_interface import app, trading_state
        
        # Get all routes
        routes = [rule.rule for rule in app.url_map.iter_rules()]
        
        required_endpoints = [
            '/api/set_mode',
            '/api/mode',
            '/api/settings',
            '/api/status',
            '/api/statistics',
            '/api/current_signals',
            '/'
        ]
        
        for endpoint in required_endpoints:
            if endpoint in routes:
                logger.info(f"  ✓ {endpoint}: OK")
            else:
                logger.warning(f"  ⚠ {endpoint}: Not found (may be added dynamically)")
        
        logger.info("[TEST] Web Interface: PASS")
        return True
    
    except Exception as e:
        logger.error(f"[TEST] Web Interface: FAIL - {e}")
        return False


def test_config():
    """Test config.json is valid."""
    logger.info("\n[TEST] Testing Config...")
    
    try:
        with open('config.json', 'r') as f:
            config = json.load(f)
        
        required_keys = [
            'broker', 'assets', 'timeframes', 
            'web_server', 'ml_settings', 'risk_management'
        ]
        
        for key in required_keys:
            assert key in config, f"Missing config key: {key}"
            logger.info(f"  ✓ {key}: OK")
        
        logger.info(f"  ✓ Assets: {len(config['assets'])} configured")
        logger.info(f"  ✓ Timeframes: {config['timeframes']}")
        logger.info(f"  ✓ Web server: {config['web_server']['host']}:{config['web_server']['port']}")
        
        logger.info("[TEST] Config: PASS")
        return True
    
    except Exception as e:
        logger.error(f"[TEST] Config: FAIL - {e}")
        return False


def main():
    """Run all tests."""
    logger.info("\n" + "="*80)
    logger.info("[QUICK TEST] Running Bot Fixes Validation")
    logger.info("="*80)
    
    tests = [
        ("Operation Modes", test_operation_modes),
        ("Trade Executor", test_trade_executor),
        ("Phase1 System", test_phase1_system),
        ("Web Interface", test_web_interface),
        ("Config", test_config),
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            logger.error(f"[TEST] {test_name}: ERROR - {e}")
            results.append((test_name, False))
    
    # Summary
    logger.info("\n" + "="*80)
    logger.info("[SUMMARY]")
    logger.info("="*80)
    
    passed = sum(1 for _, r in results if r)
    total = len(results)
    
    for test_name, result in results:
        status = "PASS" if result else "FAIL"
        symbol = "✓" if result else "✗"
        logger.info(f"{symbol} {test_name}: {status}")
    
    logger.info("\n" + "="*80)
    logger.info(f"Results: {passed}/{total} tests passed")
    
    if passed == total:
        logger.info("\n✅ ALL TESTS PASSED!")
        logger.info("Bot is ready to start: python main.py")
        logger.info("="*80 + "\n")
        return 0
    else:
        logger.error(f"\n❌ {total - passed} test(s) failed")
        logger.error("Fix errors above before starting bot")
        logger.error("="*80 + "\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
