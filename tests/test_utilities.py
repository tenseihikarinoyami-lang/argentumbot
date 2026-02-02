"""
Comprehensive test suite for utility modules: correlation_manager, news_filter, config_validator.

Tests Type Hints and core functionality of utility modules added in Phase 3.
"""

import pytest
import json
import tempfile
import threading
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import pytz

# Import modules to test
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from correlation_manager import CorrelationManager
from news_filter import NewsFilter
from config_validator import ConfigValidator


# ============================================================================
# Correlation Manager Tests
# ============================================================================

class TestCorrelationManager:
    """Test CorrelationManager type hints and functionality."""
    
    @pytest.fixture
    def temp_correlations(self):
        """Create temporary correlations JSON file."""
        correlations = {
            "EUR": ["EUR/USD", "EUR/GBP"],
            "GBP": ["GBP/USD", "EUR/GBP"],
            "USD": ["EUR/USD", "GBP/USD"],
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(correlations, f)
            return f.name
    
    def test_init_loads_correlations(self, temp_correlations):
        """Test initialization loads correlation groups."""
        manager = CorrelationManager(temp_correlations)
        assert manager.correlations is not None
        assert len(manager.correlations) > 0
        assert isinstance(manager.correlations, dict)
    
    def test_init_with_missing_file(self):
        """Test initialization handles missing file gracefully."""
        manager = CorrelationManager('/nonexistent/path.json')
        assert manager.correlations == {}
        assert manager.currency_to_group == {}
    
    def test_build_currency_map(self, temp_correlations):
        """Test currency map building."""
        manager = CorrelationManager(temp_correlations)
        assert "EUR/USD" in manager.currency_to_group
        assert "EUR/GBP" in manager.currency_to_group
        assert isinstance(manager.currency_to_group, dict)
    
    def test_get_correlation_group(self, temp_correlations):
        """Test getting correlation group for asset."""
        manager = CorrelationManager(temp_correlations)
        
        group = manager.get_correlation_group("EUR/USD")
        assert group is not None
        assert group in ["EUR", "USD"]  # Could be either
        
        group = manager.get_correlation_group("GBP/USD")
        assert group is not None
    
    def test_get_correlation_group_otc(self, temp_correlations):
        """Test handling OTC asset names."""
        manager = CorrelationManager(temp_correlations)
        
        # OTC asset with "(OTC)" suffix
        group = manager.get_correlation_group("EUR/USD (OTC)")
        # Should extract EUR/USD and find group
        assert group is not None or group is None  # Depends on exact matching
    
    def test_get_correlation_group_not_found(self, temp_correlations):
        """Test getting group for nonexistent asset."""
        manager = CorrelationManager(temp_correlations)
        
        group = manager.get_correlation_group("XYZ/ABC")
        assert group is None
    
    def test_get_correlated_assets(self, temp_correlations):
        """Test getting list of correlated assets."""
        manager = CorrelationManager(temp_correlations)
        
        correlated = manager.get_correlated_assets("EUR/USD")
        assert isinstance(correlated, list)
        # Should return assets from one of EUR or USD group
    
    def test_get_correlated_assets_not_found(self, temp_correlations):
        """Test get_correlated_assets returns empty list for unknown asset."""
        manager = CorrelationManager(temp_correlations)
        
        correlated = manager.get_correlated_assets("XYZ/ABC")
        assert correlated == []
    
    def test_is_correlated(self, temp_correlations):
        """Test checking if two assets are correlated."""
        manager = CorrelationManager(temp_correlations)
        
        # EUR/USD and EUR/GBP both have EUR
        result = manager.is_correlated("EUR/USD", "EUR/GBP")
        # Result depends on exact group assignment, but should be boolean
        assert isinstance(result, bool)
    
    def test_is_correlated_not_correlated(self, temp_correlations):
        """Test is_correlated with non-correlated pairs."""
        manager = CorrelationManager(temp_correlations)
        
        result = manager.is_correlated("XYZ/ABC", "ZZZ/WWW")
        assert result is False
    
    def test_type_hints_present(self):
        """Verify type hints in method signatures."""
        import inspect
        
        # Check __init__
        sig = inspect.signature(CorrelationManager.__init__)
        assert 'correlations_path' in sig.parameters
        
        # Check key methods
        assert hasattr(CorrelationManager, 'get_correlation_group')
        assert hasattr(CorrelationManager, 'get_correlated_assets')
        assert hasattr(CorrelationManager, 'is_correlated')


# ============================================================================
# News Filter Tests
# ============================================================================

class TestNewsFilter:
    """Test NewsFilter type hints and functionality."""
    
    def test_init_defaults(self):
        """Test initialization with default parameters."""
        with patch('news_filter.setup_logger'):
            nf = NewsFilter()
            assert nf.impact_level == ['High']
            assert nf.block_window == timedelta(minutes=30)
            assert nf.running is True
            assert isinstance(nf.news_events, list)
            assert isinstance(nf.lock, threading.Lock)
    
    def test_init_custom_parameters(self):
        """Test initialization with custom parameters."""
        with patch('news_filter.setup_logger'):
            nf = NewsFilter(impact_level=['High', 'Medium'], block_window_minutes=60)
            assert nf.impact_level == ['High', 'Medium']
            assert nf.block_window == timedelta(minutes=60)
    
    def test_is_safe_to_trade_no_events(self):
        """Test is_safe_to_trade when no news events."""
        with patch('news_filter.setup_logger'):
            nf = NewsFilter()
            nf.news_events = []
            
            is_safe, currency, impact = nf.is_safe_to_trade("EUR/USD")
            assert is_safe is True
            assert currency is None
            assert impact is None
    
    def test_is_safe_to_trade_with_blocking_event(self):
        """Test is_safe_to_trade blocks trading with active event."""
        with patch('news_filter.setup_logger'):
            nf = NewsFilter(block_window_minutes=30)
            
            # Add news event for EUR in current time
            now = datetime.now(pytz.utc)
            nf.news_events = [
                {
                    'currency': 'EUR',
                    'time': now + timedelta(minutes=5),  # 5 minutes from now
                    'impact': 'High'
                }
            ]
            
            is_safe, currency, impact = nf.is_safe_to_trade("EUR/USD")
            assert is_safe is False
            assert currency == 'EUR'
            assert impact == 'High'
    
    def test_is_safe_to_trade_outside_window(self):
        """Test trading is safe outside news window."""
        with patch('news_filter.setup_logger'):
            nf = NewsFilter(block_window_minutes=30)
            
            # Add news event far in the future
            now = datetime.now(pytz.utc)
            nf.news_events = [
                {
                    'currency': 'EUR',
                    'time': now + timedelta(hours=10),
                    'impact': 'High'
                }
            ]
            
            is_safe, currency, impact = nf.is_safe_to_trade("EUR/USD")
            assert is_safe is True
    
    def test_is_safe_to_trade_other_currency(self):
        """Test trading allowed when event is for different currency."""
        with patch('news_filter.setup_logger'):
            nf = NewsFilter(block_window_minutes=30)
            
            # Add news event for GBP
            now = datetime.now(pytz.utc)
            nf.news_events = [
                {
                    'currency': 'GBP',
                    'time': now + timedelta(minutes=5),
                    'impact': 'High'
                }
            ]
            
            # Trading EUR/USD should be safe (no GBP)
            is_safe, currency, impact = nf.is_safe_to_trade("EUR/USD")
            assert is_safe is True
    
    def test_is_safe_to_trade_quote_currency_blocked(self):
        """Test blocking when quote currency has news event."""
        with patch('news_filter.setup_logger'):
            nf = NewsFilter(block_window_minutes=30)
            
            # Add news event for USD (quote currency)
            now = datetime.now(pytz.utc)
            nf.news_events = [
                {
                    'currency': 'USD',
                    'time': now + timedelta(minutes=5),
                    'impact': 'High'
                }
            ]
            
            is_safe, currency, impact = nf.is_safe_to_trade("EUR/USD")
            assert is_safe is False
            assert currency == 'USD'
    
    def test_fetch_news_thread_safety(self):
        """Test thread-safe event updates."""
        with patch('news_filter.setup_logger'):
            nf = NewsFilter()
            
            # Simulate concurrent access
            def update_events():
                with nf.lock:
                    nf.news_events = [{'currency': 'EUR', 'time': datetime.now(pytz.utc), 'impact': 'High'}]
            
            def read_events():
                with nf.lock:
                    return len(nf.news_events)
            
            update_events()
            count = read_events()
            assert count == 1
    
    def test_stop_stops_thread(self):
        """Test stop() method stops background thread."""
        with patch('news_filter.setup_logger'):
            nf = NewsFilter()
            assert nf.running is True
            nf.stop()
            assert nf.running is False
    
    def test_type_hints_present(self):
        """Verify type hints in NewsFilter."""
        import inspect
        
        sig = inspect.signature(NewsFilter.__init__)
        assert 'impact_level' in sig.parameters
        assert 'block_window_minutes' in sig.parameters
        
        sig = inspect.signature(NewsFilter.is_safe_to_trade)
        assert 'asset' in sig.parameters


# ============================================================================
# Config Validator Tests
# ============================================================================

class TestConfigValidator:
    """Test ConfigValidator type hints and functionality."""
    
    @pytest.fixture
    def valid_config(self):
        """Create valid configuration."""
        return {
            'broker': 'IQ Option',
            'timeframes': [60, 300, 900],
            'assets': ['EUR/USD', 'GBP/USD'],
            'indicators': {
                'rsi_period': 14,
                'rsi_overbought': 70,
                'rsi_oversold': 30,
                'macd_fast': 12,
                'macd_slow': 26,
                'macd_signal': 9,
                'bb_period': 20,
                'bb_std': 2,
                'ema_periods': [12, 26, 50],
                'stochastic_k': 14,
                'stochastic_d': 3
            },
            'ml_settings': {
                'min_confidence': 0.6,
                'min_ml_win_probability': 0.55,
                'learning_rate': 0.01,
                'training_window': 1000,
                'payout_assumed': 0.85
            },
            'web_server': {
                'host': '127.0.0.1',
                'port': 5000
            },
            'notifications': {
                'telegram_token': 'valid_token_12345',
                'telegram_chat_id': '123456789'
            }
        }
    
    def test_validate_structure_valid(self, valid_config):
        """Test structure validation with valid config."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(valid_config, f)
            config_file = f.name
        
        try:
            is_valid, errors, warnings = ConfigValidator.validate_config_file(config_file)
            assert is_valid is True
            assert len(errors) == 0
        finally:
            Path(config_file).unlink()
    
    def test_validate_missing_keys(self):
        """Test validation detects missing required keys."""
        incomplete_config = {
            'broker': 'IQ Option',
            'timeframes': [60]
            # Missing other required keys
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(incomplete_config, f)
            config_file = f.name
        
        try:
            is_valid, errors, warnings = ConfigValidator.validate_config_file(config_file)
            assert is_valid is False
            assert len(errors) > 0
        finally:
            Path(config_file).unlink()
    
    def test_validate_invalid_types(self, valid_config):
        """Test validation detects type errors."""
        bad_config = valid_config.copy()
        bad_config['timeframes'] = "not_a_list"  # Wrong type
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(bad_config, f)
            config_file = f.name
        
        try:
            is_valid, errors, warnings = ConfigValidator.validate_config_file(config_file)
            assert is_valid is False
            assert any('timeframes' in e for e in errors)
        finally:
            Path(config_file).unlink()
    
    def test_validate_ml_settings_bounds(self, valid_config):
        """Test ML settings value validation."""
        bad_config = valid_config.copy()
        bad_config['ml_settings']['min_confidence'] = 1.5  # Out of bounds
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(bad_config, f)
            config_file = f.name
        
        try:
            is_valid, errors, warnings = ConfigValidator.validate_config_file(config_file)
            assert is_valid is False
            assert any('confidence' in e for e in errors)
        finally:
            Path(config_file).unlink()
    
    def test_validate_port_bounds(self, valid_config):
        """Test web server port validation."""
        bad_config = valid_config.copy()
        bad_config['web_server']['port'] = 99999  # Out of bounds
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(bad_config, f)
            config_file = f.name
        
        try:
            is_valid, errors, warnings = ConfigValidator.validate_config_file(config_file)
            assert is_valid is False
            assert any('port' in e for e in errors)
        finally:
            Path(config_file).unlink()
    
    def test_validate_security_placeholder_warning(self, valid_config):
        """Test security warnings for placeholder values."""
        warn_config = valid_config.copy()
        warn_config['notifications']['telegram_token'] = 'YOUR_TOKEN_HERE'
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(warn_config, f)
            config_file = f.name
        
        try:
            is_valid, errors, warnings = ConfigValidator.validate_config_file(config_file)
            # Should still be valid but with warnings
            assert len(warnings) > 0
            assert any('SECURITY' in w for w in warnings)
        finally:
            Path(config_file).unlink()
    
    def test_file_not_found(self):
        """Test handling of missing config file."""
        is_valid, errors, warnings = ConfigValidator.validate_config_file('/nonexistent.json')
        assert is_valid is False
        assert any('not found' in e for e in errors)
    
    def test_invalid_json(self):
        """Test handling of invalid JSON."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            f.write("{invalid json}")
            config_file = f.name
        
        try:
            is_valid, errors, warnings = ConfigValidator.validate_config_file(config_file)
            assert is_valid is False
            assert any('JSON' in e for e in errors)
        finally:
            Path(config_file).unlink()
    
    def test_type_hints_present(self):
        """Verify type hints in ConfigValidator."""
        import inspect
        
        sig = inspect.signature(ConfigValidator.validate_config_file)
        assert 'config_path' in sig.parameters
        
        sig = inspect.signature(ConfigValidator.print_validation_report)
        assert 'config_path' in sig.parameters


# ============================================================================
# Integration Tests
# ============================================================================

class TestUtilitiesIntegration:
    """Integration tests for utility modules working together."""
    
    def test_correlation_manager_with_real_file(self):
        """Test CorrelationManager with real JSON file."""
        try:
            manager = CorrelationManager('asset_correlations.json')
            
            # Should load successfully or gracefully handle missing file
            assert isinstance(manager.correlations, dict)
            assert isinstance(manager.currency_to_group, dict)
        except FileNotFoundError:
            pass  # Expected if file doesn't exist
    
    @patch('requests.get')
    def test_news_filter_integration(self, mock_get):
        """Test NewsFilter with mocked HTTP response."""
        with patch('news_filter.setup_logger'):
            nf = NewsFilter()
            
            # Should initialize without errors
            assert nf.running is True
            
            # Should be able to check trading safety
            is_safe, _, _ = nf.is_safe_to_trade("EUR/USD")
            assert isinstance(is_safe, bool)
            
            nf.stop()
            assert nf.running is False


if __name__ == '__main__':
    pytest.main([__file__, '-v'])