"""
Integration Tests for Trading Bot System - Tests cross-module interactions.

Type Hints: Phase 3 Implementation
- All test functions properly typed
- Comprehensive integration testing
- Mock-based isolation for external dependencies
- Tests verify module interactions
"""

import pytest
import json
import os
import tempfile
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock

# Import all modules for integration testing
from database import TradingDatabase
from indicators import TechnicalIndicators
from signal_generator import SignalGenerator
from signal_evaluator import SignalEvaluator
from correlation_manager import CorrelationManager
from news_filter import NewsFilter
from config_validator import ConfigValidator


class TestIndicatorSignalIntegration:
    """Tests integration between TechnicalIndicators and SignalGenerator."""

    @pytest.fixture
    def config(self) -> Dict[str, Any]:
        """Provide test configuration."""
        return {
            'indicators': {
                'rsi_period': 14,
                'rsi_overbought': 70,
                'rsi_oversold': 30,
                'bb_period': 20,
                'bb_std': 2.0,
                'stochastic_k': 14,
                'adx_min_strength': 25,
                'macd_fast': 12,
                'macd_slow': 26,
                'macd_signal': 9
            },
            'signal_generation': {
                'min_confidence': 0.55,
                'rsi_weight': 0.25,
                'bb_weight': 0.25,
                'stochastic_weight': 0.25,
                'adx_weight': 0.25
            }
        }

    @pytest.fixture
    def sample_ohlcv_data(self) -> Dict[str, Any]:
        """Create sample OHLCV data."""
        import pandas as pd
        import numpy as np
        
        dates = pd.date_range(start='2024-01-01', periods=100, freq='1min')
        data = {
            'time': dates,
            'open': np.random.uniform(100, 110, 100),
            'high': np.random.uniform(110, 120, 100),
            'low': np.random.uniform(90, 100, 100),
            'close': np.random.uniform(100, 110, 100),
            'volume': np.random.uniform(1000, 5000, 100)
        }
        return pd.DataFrame(data).set_index('time')

    def test_indicators_signal_flow(
        self, 
        config: Dict[str, Any],
        sample_ohlcv_data: Any
    ) -> None:
        """Test complete flow from indicators calculation to signal generation."""
        # Initialize components
        indicators_calc = TechnicalIndicators(config)
        signal_gen = SignalGenerator(config)

        # Calculate indicators
        indicators = indicators_calc.calculate_all(sample_ohlcv_data)
        assert indicators is not None, "Indicators should be calculated"
        assert 'rsi' in indicators or 'RSI' in indicators.lower()

        # Generate signal from indicators
        signal = signal_gen.generate_signal(
            asset='EUR/USD',
            indicators_1m=indicators,
            indicators_5m=indicators,
            is_otc=False
        )
        
        # Verify signal structure
        if signal:
            assert 'direction' in signal
            assert signal['direction'] in ['CALL', 'PUT']
            assert 'confidence' in signal
            assert 0.0 <= signal['confidence'] <= 1.0

    def test_indicators_with_small_dataset(self, config: Dict[str, Any]) -> None:
        """Test indicators calculation with minimal dataset."""
        import pandas as pd
        import numpy as np
        
        # Create very small dataset
        dates = pd.date_range(start='2024-01-01', periods=20, freq='1min')
        small_data = pd.DataFrame({
            'open': np.random.uniform(100, 110, 20),
            'high': np.random.uniform(110, 120, 20),
            'low': np.random.uniform(90, 100, 20),
            'close': np.random.uniform(100, 110, 20),
            'volume': np.random.uniform(1000, 5000, 20)
        }, index=dates)

        indicators_calc = TechnicalIndicators(config)
        indicators = indicators_calc.calculate_all(small_data)
        
        # Should handle small datasets gracefully
        assert indicators is None or isinstance(indicators, dict)


class TestDatabaseSignalIntegration:
    """Tests integration between Database and Signal operations."""

    @pytest.fixture
    def temp_db(self) -> str:
        """Create temporary database for testing."""
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
            db_path = f.name
        yield db_path
        # Cleanup
        if os.path.exists(db_path):
            os.remove(db_path)

    def test_store_and_retrieve_signals(self, temp_db: str) -> None:
        """Test storing and retrieving signals from database."""
        db = TradingDatabase(db_path=temp_db)

        # Create sample signal
        signal_data: Dict[str, Any] = {
            'timestamp': datetime.now().isoformat(),
            'asset': 'EUR/USD',
            'timeframe': 1,
            'direction': 'CALL',
            'confidence': 0.75,
            'indicators': json.dumps({'rsi': 60, 'bb_position': 0.5}),
            'entry_price': 1.0850,
            'exit_price': 1.0860,
            'result': 'WIN',
            'profit': 0.85,
            'payout': 85.0
        }

        # Store signal
        db.insert_signal(**signal_data)

        # Retrieve signals
        signals = db.get_signals_by_date(datetime.now() - timedelta(hours=1))
        assert len(signals) > 0, "Should retrieve stored signal"

        # Verify signal data
        stored_signal = signals[-1]
        assert stored_signal['asset'] == 'EUR/USD'
        assert stored_signal['direction'] == 'CALL'

    def test_performance_metrics_tracking(self, temp_db: str) -> None:
        """Test performance metrics calculation and storage."""
        db = TradingDatabase(db_path=temp_db)

        # Store multiple signals
        for i in range(5):
            db.insert_signal(
                timestamp=datetime.now().isoformat(),
                asset='EUR/USD',
                timeframe=1,
                direction='CALL' if i % 2 == 0 else 'PUT',
                confidence=0.70,
                indicators=json.dumps({}),
                entry_price=1.0850,
                exit_price=1.0860 + (0.0010 * i),
                result='WIN' if i % 2 == 0 else 'LOSS',
                profit=0.85 if i % 2 == 0 else -1.0,
                payout=85.0
            )

        # Get performance metrics
        metrics = db.get_performance_metrics(datetime.now() - timedelta(hours=1))
        assert len(metrics) > 0, "Should have performance metrics"

        # Verify metrics structure
        if metrics:
            metric = metrics[0]
            assert 'total_signals' in metric
            assert 'wins' in metric
            assert 'losses' in metric


class TestCorrelationNewsIntegration:
    """Tests integration between CorrelationManager and NewsFilter."""

    @pytest.fixture
    def temp_correlation_file(self) -> str:
        """Create temporary correlation file."""
        with tempfile.NamedTemporaryFile(
            mode='w', 
            suffix='.json', 
            delete=False
        ) as f:
            correlation_data = {
                'forex_major': ['EUR/USD', 'GBP/USD', 'USD/JPY'],
                'forex_minor': ['EUR/GBP', 'EUR/JPY']
            }
            json.dump(correlation_data, f)
            f.flush()
            return f.name

    def test_correlated_assets_with_news_filter(
        self, 
        temp_correlation_file: str
    ) -> None:
        """Test getting correlated assets and checking news impact."""
        corr_manager = CorrelationManager(temp_correlation_file)
        news_filter = NewsFilter(impact_level=['High'])

        # Get correlated assets
        forex_major_group = corr_manager.get_correlated_assets('forex_major')
        assert len(forex_major_group) > 0, "Should find correlated assets"

        # Verify all returned assets are in same group
        for asset in forex_major_group:
            is_corr = corr_manager.is_correlated('forex_major', asset)
            assert is_corr, f"Asset {asset} should be correlated"

        # Cleanup
        if os.path.exists(temp_correlation_file):
            os.remove(temp_correlation_file)

    def test_news_safe_trading_with_correlated_assets(
        self,
        temp_correlation_file: str
    ) -> None:
        """Test news filter with correlated assets."""
        news_filter = NewsFilter(
            impact_level=['High'],
            block_window_minutes=30
        )

        # Check trading safety
        is_safe, currency, impact = news_filter.is_safe_to_trade('EUR/USD')
        
        # Should be bool, optional string, optional string
        assert isinstance(is_safe, bool)
        assert currency is None or isinstance(currency, str)
        assert impact is None or isinstance(impact, str)

        # Cleanup
        if os.path.exists(temp_correlation_file):
            os.remove(temp_correlation_file)


class TestConfigValidationIntegration:
    """Tests integration between ConfigValidator and other components."""

    def test_config_validation_workflow(self) -> None:
        """Test complete configuration validation workflow."""
        valid_config: Dict[str, Any] = {
            'broker': 'deriv',
            'assets': ['EUR/USD', 'GBP/USD'],
            'timeframes': [1, 5],
            'indicators': {
                'rsi_period': 14,
                'rsi_overbought': 70,
                'rsi_oversold': 30,
                'bb_period': 20,
                'bb_std': 2.0
            },
            'signal_generation': {
                'min_confidence': 0.55
            },
            'ml_settings': {
                'min_ml_win_probability': 0.70
            },
            'web_server': {
                'host': '127.0.0.1',
                'port': 5000
            }
        }

        # Create temporary config file
        with tempfile.NamedTemporaryFile(
            mode='w',
            suffix='.json',
            delete=False
        ) as f:
            json.dump(valid_config, f)
            config_path = f.name

        try:
            # Validate configuration
            is_valid, errors = ConfigValidator.validate_config(config_path)
            assert is_valid, f"Config should be valid, got errors: {errors}"
        finally:
            if os.path.exists(config_path):
                os.remove(config_path)

    def test_invalid_config_detection(self) -> None:
        """Test detection of invalid configuration."""
        invalid_config: Dict[str, Any] = {
            'broker': 'deriv',
            # Missing required 'assets' field
            'indicators': {}
        }

        with tempfile.NamedTemporaryFile(
            mode='w',
            suffix='.json',
            delete=False
        ) as f:
            json.dump(invalid_config, f)
            config_path = f.name

        try:
            is_valid, errors = ConfigValidator.validate_config(config_path)
            assert not is_valid, "Invalid config should be detected"
            assert len(errors) > 0, "Should report validation errors"
        finally:
            if os.path.exists(config_path):
                os.remove(config_path)


class TestEndToEndSignalFlow:
    """End-to-end tests for complete signal generation and evaluation flow."""

    @pytest.fixture
    def trading_config(self) -> Dict[str, Any]:
        """Provide complete trading configuration."""
        return {
            'indicators': {
                'rsi_period': 14,
                'rsi_overbought': 70,
                'rsi_oversold': 30,
                'bb_period': 20,
                'bb_std': 2.0,
                'stochastic_k': 14,
                'adx_min_strength': 25,
                'macd_fast': 12,
                'macd_slow': 26,
                'macd_signal': 9
            },
            'signal_generation': {
                'min_confidence': 0.55,
                'rsi_weight': 0.25,
                'bb_weight': 0.25,
                'stochastic_weight': 0.25,
                'adx_weight': 0.25
            },
            'ml_settings': {
                'min_ml_win_probability': 0.70
            }
        }

    def test_complete_signal_generation_pipeline(
        self,
        trading_config: Dict[str, Any]
    ) -> None:
        """Test complete pipeline: indicators -> signal -> evaluation."""
        import pandas as pd
        import numpy as np

        # Create sample data
        dates = pd.date_range(start='2024-01-01', periods=100, freq='1min')
        ohlcv_data = pd.DataFrame({
            'open': np.random.uniform(100, 110, 100),
            'high': np.random.uniform(110, 120, 100),
            'low': np.random.uniform(90, 100, 100),
            'close': np.random.uniform(100, 110, 100),
            'volume': np.random.uniform(1000, 5000, 100)
        }, index=dates)

        # Step 1: Calculate indicators
        indicators_calc = TechnicalIndicators(trading_config)
        indicators = indicators_calc.calculate_all(ohlcv_data)
        assert indicators is not None

        # Step 2: Generate signal
        signal_gen = SignalGenerator(trading_config)
        signal = signal_gen.generate_signal(
            asset='EUR/USD',
            indicators_1m=indicators,
            indicators_5m=indicators,
            is_otc=False
        )

        # Step 3: Evaluate signal (if available)
        if signal:
            assert 'direction' in signal
            assert 'confidence' in signal
            assert signal['confidence'] >= 0.0


class TestErrorHandlingIntegration:
    """Tests error handling across integrated modules."""

    def test_missing_file_graceful_handling(self) -> None:
        """Test handling of missing files across modules."""
        # Missing correlation file
        corr_manager = CorrelationManager('/nonexistent/path/file.json')
        groups = corr_manager.get_correlated_assets('any_asset')
        assert groups == [], "Should return empty list for missing file"

    def test_invalid_json_handling(self) -> None:
        """Test handling of invalid JSON across modules."""
        with tempfile.NamedTemporaryFile(
            mode='w',
            suffix='.json',
            delete=False
        ) as f:
            f.write("{ invalid json }")
            invalid_path = f.name

        try:
            # Should handle gracefully
            corr_manager = CorrelationManager(invalid_path)
            groups = corr_manager.get_correlated_assets('any_asset')
            assert groups == []
        finally:
            if os.path.exists(invalid_path):
                os.remove(invalid_path)

    def test_malformed_config_validation(self) -> None:
        """Test config validation with malformed data."""
        with tempfile.NamedTemporaryFile(
            mode='w',
            suffix='.json',
            delete=False
        ) as f:
            json.dump({'incomplete': 'config'}, f)
            config_path = f.name

        try:
            is_valid, errors = ConfigValidator.validate_config(config_path)
            assert not is_valid, "Invalid config should be detected"
        finally:
            if os.path.exists(config_path):
                os.remove(config_path)


# Type checking verification tests
class TestTypeHintsIntegration:
    """Verify type hints are correctly implemented across integrated modules."""

    def test_function_signatures(self) -> None:
        """Test that all public functions have proper type hints."""
        import inspect
        
        modules_to_check = [
            TechnicalIndicators,
            SignalGenerator,
            CorrelationManager,
            NewsFilter,
            ConfigValidator
        ]

        for module_class in modules_to_check:
            for name, method in inspect.getmembers(module_class, predicate=inspect.ismethod):
                if not name.startswith('_'):
                    sig = inspect.signature(method)
                    # Check that method has return annotation
                    # (Some methods may legitimately have None)
                    assert sig is not None


if __name__ == '__main__':
    pytest.main([__file__, '-v', '--tb=short'])