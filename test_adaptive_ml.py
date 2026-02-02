"""
Test Suite for Adaptive ML System

Validates that all components work together correctly before full integration.
"""

import sys
import logging
from typing import Dict, Any

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(name)s - %(levelname)s: %(message)s'
)
logger = logging.getLogger(__name__)


def test_imports():
    """Test that all new modules import correctly."""
    logger.info("="*60)
    logger.info("TEST 1: Module Imports")
    logger.info("="*60)
    
    try:
        from signals_filter import SignalFilter
        logger.info("✅ signals_filter imported")
    except Exception as e:
        logger.error(f"❌ Failed to import signals_filter: {e}")
        return False
    
    try:
        from retraining_engine import ContinuousLearningEngine
        logger.info("✅ retraining_engine imported")
    except Exception as e:
        logger.error(f"❌ Failed to import retraining_engine: {e}")
        return False
    
    try:
        from database_extensions import add_extensions_to_database
        logger.info("✅ database_extensions imported")
    except Exception as e:
        logger.error(f"❌ Failed to import database_extensions: {e}")
        return False
    
    try:
        from ml_model_adaptive import AdaptiveMLModel
        logger.info("✅ ml_model_adaptive imported")
    except Exception as e:
        logger.error(f"❌ Failed to import ml_model_adaptive: {e}")
        return False
    
    logger.info("✅ All module imports successful\n")
    return True


def test_signal_filter():
    """Test SignalFilter functionality."""
    logger.info("="*60)
    logger.info("TEST 2: Signal Filter")
    logger.info("="*60)
    
    try:
        from signals_filter import SignalFilter
        
        # Create filter instance
        sf = SignalFilter()
        logger.info("✅ SignalFilter instantiated")
        
        # Test with mock signal
        mock_signal = {
            'direction': 'CALL',
            'confidence': 0.75,
            'ml_probability': 0.65,
            'expiration_minutes': 5,
        }
        
        mock_indicators = {
            'ADX': 30,
            'EMA_slope': 0.5,
            'BB_position': 0.7,
            'ATR': 1.5,
            'ATR_SMA': 1.2,
        }
        
        score, breakdown = sf.score_signal(mock_signal, 'EUR/USD', mock_indicators)
        logger.info(f"✅ Signal scored: {score:.3f}")
        logger.info(f"   Breakdown: {breakdown['scores']}")
        
        # Test dynamic threshold
        threshold = sf.get_dynamic_threshold()
        logger.info(f"✅ Dynamic threshold calculated: {threshold:.3f}")
        
        logger.info("✅ SignalFilter tests passed\n")
        return True
    
    except Exception as e:
        logger.error(f"❌ SignalFilter test failed: {e}", exc_info=True)
        return False


def test_learning_engine():
    """Test ContinuousLearningEngine functionality."""
    logger.info("="*60)
    logger.info("TEST 3: Learning Engine")
    logger.info("="*60)
    
    try:
        from retraining_engine import ContinuousLearningEngine
        
        # Create engine instance
        engine = ContinuousLearningEngine(ml_model=None, database=None)
        logger.info("✅ ContinuousLearningEngine instantiated")
        
        # Test trigger checking
        mock_stats = {
            'total': 50,
            'win_rate': 0.60,
            'avg_confidence': 0.70,
        }
        
        reason = engine.check_retrain_trigger(mock_stats)
        logger.info(f"✅ Trigger check passed (reason: {reason or 'None'})")
        
        # Test signal recording
        engine.record_signal_processed()
        logger.info(f"✅ Signal recorded (total: {engine.signals_since_retrain})")
        
        # Test health metrics
        health = engine.get_model_health_metrics()
        logger.info(f"✅ Health metrics retrieved: v{health['model_version']}")
        
        logger.info("✅ LearningEngine tests passed\n")
        return True
    
    except Exception as e:
        logger.error(f"❌ LearningEngine test failed: {e}", exc_info=True)
        return False


def test_database_extensions():
    """Test database extension methods."""
    logger.info("="*60)
    logger.info("TEST 4: Database Extensions")
    logger.info("="*60)
    
    try:
        from database import TradingDatabase
        from database_extensions import add_extensions_to_database
        
        # Create in-memory test database
        db = TradingDatabase(':memory:')
        logger.info("✅ Test database created")
        
        # Add extensions
        add_extensions_to_database(db)
        logger.info("✅ Extensions added to database")
        
        # Verify methods exist
        assert hasattr(db, 'get_asset_win_rate'), "Missing get_asset_win_rate"
        assert hasattr(db, 'get_recent_trades'), "Missing get_recent_trades"
        assert hasattr(db, 'record_trade'), "Missing record_trade"
        logger.info("✅ All extension methods available")
        
        # Test calling methods
        wr = db.get_asset_win_rate('EUR/USD')
        logger.info(f"✅ get_asset_win_rate returned: {wr}")
        
        trades = db.get_recent_trades(10)
        logger.info(f"✅ get_recent_trades returned: {len(trades)} trades")
        
        logger.info("✅ Database extensions tests passed\n")
        return True
    
    except Exception as e:
        logger.error(f"❌ Database extensions test failed: {e}", exc_info=True)
        return False


def test_adaptive_ml():
    """Test AdaptiveMLModel wrapper."""
    logger.info("="*60)
    logger.info("TEST 5: Adaptive ML Model")
    logger.info("="*60)
    
    try:
        from database import TradingDatabase
        from database_extensions import add_extensions_to_database
        from ml_model_adaptive import AdaptiveMLModel
        
        # Create mock ML model
        class MockMLModel:
            def __init__(self):
                self.is_trained = False
            
            def evaluate_and_adjust_signal(self, signal, indicators):
                return signal
            
            def train(self, database, initial_training=False):
                self.is_trained = True
                return True
            
            def copy_current_model(self):
                return None
            
            def restore_model(self, backup):
                pass
        
        # Create test database and model
        db = TradingDatabase(':memory:')
        add_extensions_to_database(db)
        
        ml_model = MockMLModel()
        logger.info("✅ Mock ML model created")
        
        # Wrap in adaptive model
        adaptive = AdaptiveMLModel(ml_model, db)
        logger.info("✅ AdaptiveMLModel instantiated")
        
        # Test evaluation
        mock_signal = {
            'direction': 'CALL',
            'confidence': 0.75,
            'ml_probability': 0.65,
        }
        
        mock_indicators = {
            'ADX': 30,
            'EMA_slope': 0.5,
            'BB_position': 0.7,
            'ATR': 1.5,
            'ATR_SMA': 1.2,
        }
        
        score, should_execute, details = adaptive.evaluate_and_filter_signal(
            mock_signal, 'EUR/USD', mock_indicators
        )
        logger.info(f"✅ Signal evaluated: score={score:.3f}, execute={should_execute}")
        
        # Test recording
        adaptive.record_signal_processed()
        logger.info(f"✅ Signal recorded")
        
        # Test health
        health = adaptive.get_model_health()
        logger.info(f"✅ Health metrics: v{health.get('model_version')}")
        
        logger.info("✅ AdaptiveMLModel tests passed\n")
        return True
    
    except Exception as e:
        logger.error(f"❌ AdaptiveMLModel test failed: {e}", exc_info=True)
        return False


def run_all_tests():
    """Run all tests and report results."""
    logger.info("\n")
    logger.info("╔" + "="*58 + "╗")
    logger.info("║" + " "*58 + "║")
    logger.info("║" + "  ADAPTIVE ML SYSTEM - INTEGRATION TEST SUITE  ".center(58) + "║")
    logger.info("║" + " "*58 + "║")
    logger.info("╚" + "="*58 + "╝")
    logger.info("")
    
    tests = [
        ("Module Imports", test_imports),
        ("Signal Filter", test_signal_filter),
        ("Learning Engine", test_learning_engine),
        ("Database Extensions", test_database_extensions),
        ("Adaptive ML Model", test_adaptive_ml),
    ]
    
    results = {}
    for test_name, test_func in tests:
        try:
            results[test_name] = test_func()
        except Exception as e:
            logger.error(f"❌ Unexpected error in {test_name}: {e}")
            results[test_name] = False
    
    # Summary
    logger.info("="*60)
    logger.info("TEST SUMMARY")
    logger.info("="*60)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, passed_flag in results.items():
        status = "✅ PASS" if passed_flag else "❌ FAIL"
        logger.info(f"{status}: {test_name}")
    
    logger.info("="*60)
    logger.info(f"RESULT: {passed}/{total} tests passed")
    logger.info("="*60)
    
    if passed == total:
        logger.info("\n🎉 All tests passed! Ready for integration.")
        return 0
    else:
        logger.error(f"\n⚠️  {total - passed} test(s) failed. Review errors above.")
        return 1


if __name__ == '__main__':
    sys.exit(run_all_tests())
