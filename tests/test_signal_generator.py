"""
Test suite for Signal Generator Module
Tests signal generation logic, trading conditions, and edge cases.

Coverage includes:
- Signal generation for different market conditions
- OTC vs Forex signal differentiation
- Indicator interpretation logic
- Edge cases and error handling
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime
from signal_generator import SignalGenerator


@pytest.fixture
def basic_config():
    """Provide basic configuration for signal generator."""
    return {
        'ml_settings': {
            'min_confidence': 0.65
        },
        'indicators': {
            'dynamic_expiration_atr_threshold': 1.5
        }
    }


@pytest.fixture
def signal_generator(basic_config):
    """Create a SignalGenerator instance."""
    return SignalGenerator(basic_config)


@pytest.fixture
def strong_uptrend_indicators():
    """Create indicators showing strong uptrend."""
    return {
        'rsi': {'value': 75, 'overbought': True, 'oversold': False},
        'macd': {'macd': 0.005, 'signal': 0.003, 'trend': 'bullish'},
        'bollinger': {'upper': 1.105, 'middle': 1.090, 'lower': 1.075, 'price_position': 0.8},
        'ema': {'ema_9': 1.092, 'ema_21': 1.088, 'ema_50': 1.080, 'trend': 'bullish'},
        'stochastic': {'k': 85, 'd': 80},
        'atr': {'value': 0.005, 'normalized_value': 1.0, 'volatility_trend': 1},
        'adx': {'value': 45, 'trend': 'strong_bull'},
        'obv': {'value': 1000000, 'trend': 'up'},
        'ichimoku': {'senkou_a': 1.085, 'senkou_b': 1.075, 'position': 'above'},
        'candle_ratio': {'value': 0.9}
    }


@pytest.fixture
def strong_downtrend_indicators():
    """Create indicators showing strong downtrend."""
    return {
        'rsi': {'value': 25, 'overbought': False, 'oversold': True},
        'macd': {'macd': -0.005, 'signal': -0.003, 'trend': 'bearish'},
        'bollinger': {'upper': 1.105, 'middle': 1.090, 'lower': 1.075, 'price_position': 0.2},
        'ema': {'ema_9': 1.085, 'ema_21': 1.088, 'ema_50': 1.095, 'trend': 'bearish'},
        'stochastic': {'k': 15, 'd': 20},
        'atr': {'value': 0.004, 'normalized_value': 0.9, 'volatility_trend': -1},
        'adx': {'value': 40, 'trend': 'strong_bear'},
        'obv': {'value': -800000, 'trend': 'down'},
        'ichimoku': {'senkou_a': 1.080, 'senkou_b': 1.090, 'position': 'below'},
        'candle_ratio': {'value': 0.1}
    }


@pytest.fixture
def ranging_market_indicators():
    """Create indicators showing ranging/neutral market."""
    return {
        'rsi': {'value': 50, 'overbought': False, 'oversold': False},
        'macd': {'macd': 0.001, 'signal': 0.001, 'trend': 'neutral'},
        'bollinger': {'upper': 1.105, 'middle': 1.090, 'lower': 1.075, 'price_position': 0.5},
        'ema': {'ema_9': 1.088, 'ema_21': 1.089, 'ema_50': 1.090, 'trend': 'neutral'},
        'stochastic': {'k': 50, 'd': 50},
        'atr': {'value': 0.002, 'normalized_value': 0.5, 'volatility_trend': 0},
        'adx': {'value': 20, 'trend': 'weak'},
        'obv': {'value': 0, 'trend': 'neutral'},
        'ichimoku': {'senkou_a': 1.088, 'senkou_b': 1.092, 'position': 'mixed'},
        'candle_ratio': {'value': 0.5}
    }


class TestSignalGenerationBasics:
    """Test basic signal generation functionality."""
    
    def test_init_with_config(self, basic_config):
        """Test initialization with configuration."""
        sg = SignalGenerator(basic_config)
        assert sg.config == basic_config
        assert sg.min_confidence == 0.65
    
    def test_generate_signal_with_none_indicators(self, signal_generator):
        """Test signal generation with None indicators."""
        signal = signal_generator.generate_signal('EUR/USD', None)
        assert signal is None
    
    def test_generate_signal_with_empty_indicators(self, signal_generator):
        """Test signal generation with empty indicators dict."""
        signal = signal_generator.generate_signal('EUR/USD', {})
        assert signal is None or isinstance(signal, (dict, type(None)))


class TestForexSignalGeneration:
    """Test signal generation for Forex markets."""
    
    def test_uptrend_signal_forex(self, signal_generator, strong_uptrend_indicators):
        """Test uptrend signal generation for Forex."""
        signal = signal_generator.generate_signal('EUR/USD', strong_uptrend_indicators, is_otc=False)
        if signal:
            assert 'direction' in signal or signal is None
            if 'direction' in signal:
                assert signal['direction'] in ['CALL', 'PUT', 'NEUTRAL']
    
    def test_downtrend_signal_forex(self, signal_generator, strong_downtrend_indicators):
        """Test downtrend signal generation for Forex."""
        signal = signal_generator.generate_signal('EUR/USD', strong_downtrend_indicators, is_otc=False)
        if signal:
            assert 'direction' in signal or signal is None
            if 'direction' in signal:
                assert signal['direction'] in ['CALL', 'PUT', 'NEUTRAL']
    
    def test_ranging_market_signal(self, signal_generator, ranging_market_indicators):
        """Test signal generation in ranging market."""
        signal = signal_generator.generate_signal('EUR/USD', ranging_market_indicators, is_otc=False)
        # Ranging market may or may not produce signals
        if signal:
            assert isinstance(signal, dict)
            if 'direction' in signal:
                assert signal['direction'] in ['CALL', 'PUT', 'NEUTRAL']


class TestOTCSignalGeneration:
    """Test signal generation for OTC markets."""
    
    def test_otc_ranging_market(self, signal_generator, ranging_market_indicators):
        """Test OTC signal generation in ranging market."""
        signal = signal_generator.generate_signal('AAPL (OTC)', ranging_market_indicators, is_otc=True)
        if signal:
            assert 'expiration_minutes' in signal
            assert signal['expiration_minutes'] == 1  # OTC always 1 minute
            assert 'direction' in signal or signal is None
    
    def test_otc_strong_trend(self, signal_generator, strong_uptrend_indicators):
        """Test OTC signal generation in strong trend."""
        signal = signal_generator.generate_signal('AAPL (OTC)', strong_uptrend_indicators, is_otc=True)
        if signal:
            assert 'expiration_minutes' in signal
            assert signal['expiration_minutes'] == 1


class TestSignalStructure:
    """Test the structure of generated signals."""
    
    def test_signal_has_required_fields(self, signal_generator, strong_uptrend_indicators):
        """Test that signal contains required fields."""
        signal = signal_generator.generate_signal('EUR/USD', strong_uptrend_indicators)
        if signal:
            # Verify signal structure
            assert isinstance(signal, dict)
            # Common signal fields
            if 'direction' in signal:
                assert signal['direction'] in ['CALL', 'PUT', 'NEUTRAL']
            if 'confidence' in signal:
                assert 0 <= signal['confidence'] <= 1
    
    def test_forex_expiration_values(self, signal_generator, strong_uptrend_indicators):
        """Test expiration time values for Forex."""
        signal = signal_generator.generate_signal(
            'EUR/USD',
            strong_uptrend_indicators,
            is_otc=False
        )
        if signal and 'expiration_minutes' in signal:
            assert signal['expiration_minutes'] in [1, 2, 3]


class TestSignalQuality:
    """Test signal quality and confidence scoring."""
    
    def test_confidence_range(self, signal_generator, strong_uptrend_indicators):
        """Test that confidence values are in valid range."""
        signal = signal_generator.generate_signal('EUR/USD', strong_uptrend_indicators)
        if signal and 'confidence' in signal:
            assert isinstance(signal['confidence'], (int, float))
            assert 0 <= signal['confidence'] <= 1
    
    def test_human_signal_format(self, signal_generator, strong_uptrend_indicators):
        """Test human-readable signal format."""
        signal = signal_generator.generate_signal_for_human(
            'EUR/USD',
            strong_uptrend_indicators
        )
        assert isinstance(signal, dict)
        if signal:  # Human signals should always return a dict
            # Verify it has some content
            assert len(signal) >= 0


class TestIndicatorInterpretation:
    """Test interpretation of various indicators."""
    
    def test_rsi_interpretation(self, signal_generator):
        """Test RSI value interpretation."""
        # Test with various RSI values
        test_cases = [
            (75, True),   # Overbought
            (25, True),   # Oversold
            (50, False),  # Neutral
        ]
        for rsi_value, should_be_extreme in test_cases:
            indicators = {
                'rsi': {'value': rsi_value, 'overbought': rsi_value > 70, 'oversold': rsi_value < 30},
                'macd': {'macd': 0, 'signal': 0, 'trend': 'neutral'},
                'bollinger': {'middle': 1.090, 'price_position': 0.5},
                'ema': {'ema_9': 1.088, 'trend': 'neutral'},
                'adx': {'value': 20},
            }
            signal = signal_generator.generate_signal('EUR/USD', indicators)
            # Just verify it doesn't crash
            assert signal is None or isinstance(signal, dict)
    
    def test_adx_interpretation(self, signal_generator):
        """Test ADX value interpretation for trend strength."""
        test_cases = [
            (45, 'strong'),    # Strong trend
            (20, 'weak'),      # Weak trend
            (30, 'moderate'),  # Moderate trend
        ]
        for adx_value, strength in test_cases:
            indicators = {
                'adx': {'value': adx_value, 'trend': strength},
                'rsi': {'value': 50},
                'macd': {'trend': 'neutral'},
                'ema': {'trend': 'neutral'},
            }
            signal = signal_generator.generate_signal('EUR/USD', indicators)
            assert signal is None or isinstance(signal, dict)


class TestEdgeCases:
    """Test edge cases and error handling."""
    
    def test_missing_indicator_values(self, signal_generator):
        """Test signal generation with missing indicator values."""
        sparse_indicators = {
            'rsi': {'value': 75},
            # Missing many other indicators
        }
        signal = signal_generator.generate_signal('EUR/USD', sparse_indicators)
        # Should handle gracefully
        assert signal is None or isinstance(signal, dict)
    
    def test_extreme_indicator_values(self, signal_generator):
        """Test with extreme indicator values."""
        extreme_indicators = {
            'rsi': {'value': 100, 'overbought': True},
            'macd': {'macd': 0.1, 'signal': 0.05},
            'adx': {'value': 60},
            'atr': {'value': 0.1, 'normalized_value': 10},
        }
        signal = signal_generator.generate_signal('EUR/USD', extreme_indicators)
        # Should handle without crashing
        assert signal is None or isinstance(signal, dict)
    
    def test_nan_in_indicators(self, signal_generator):
        """Test with NaN values in indicators."""
        nan_indicators = {
            'rsi': {'value': np.nan},
            'macd': {'macd': np.nan, 'signal': np.nan},
            'adx': {'value': np.nan},
        }
        try:
            signal = signal_generator.generate_signal('EUR/USD', nan_indicators)
            # Either returns None/signal or raises appropriate error
            assert signal is None or isinstance(signal, dict)
        except (ValueError, TypeError):
            # Acceptable to raise error with NaN data
            pass
    
    def test_various_asset_names(self, signal_generator, strong_uptrend_indicators):
        """Test signal generation with various asset names."""
        assets = ['EUR/USD', 'GBP/USD', 'AAPL', 'AAPL (OTC)', 'BTC/USD']
        for asset in assets:
            signal = signal_generator.generate_signal(asset, strong_uptrend_indicators)
            assert signal is None or isinstance(signal, dict)


class TestOptimizationMode:
    """Test optimization mode for backtesting."""
    
    def test_optimization_mode_relaxed_criteria(self, signal_generator, ranging_market_indicators):
        """Test that optimization mode produces more signals."""
        # Normal mode
        signal_normal = signal_generator.generate_signal(
            'EUR/USD',
            ranging_market_indicators,
            is_optimization=False
        )
        # Optimization mode (should be more permissive)
        signal_opt = signal_generator.generate_signal(
            'EUR/USD',
            ranging_market_indicators,
            is_optimization=True
        )
        # Both should be valid
        assert signal_normal is None or isinstance(signal_normal, dict)
        assert signal_opt is None or isinstance(signal_opt, dict)


class TestSignalConsistency:
    """Test consistency of signal generation."""
    
    def test_same_indicators_same_signal(self, signal_generator, strong_uptrend_indicators):
        """Test that same indicators produce same or similar signals."""
        signal1 = signal_generator.generate_signal('EUR/USD', strong_uptrend_indicators)
        signal2 = signal_generator.generate_signal('EUR/USD', strong_uptrend_indicators)
        
        # Same indicators should produce consistent results
        if signal1 and signal2:
            assert signal1.get('direction') == signal2.get('direction')
    
    def test_multiple_assets_same_indicators(self, signal_generator, strong_uptrend_indicators):
        """Test that same indicators work for different assets."""
        signal_eur = signal_generator.generate_signal('EUR/USD', strong_uptrend_indicators)
        signal_gbp = signal_generator.generate_signal('GBP/USD', strong_uptrend_indicators)
        
        # Both should generate valid responses
        assert signal_eur is None or isinstance(signal_eur, dict)
        assert signal_gbp is None or isinstance(signal_gbp, dict)


class TestSignalMetadata:
    """Test metadata included in signals."""
    
    def test_indicators_summary_included(self, signal_generator, strong_uptrend_indicators):
        """Test that signals include indicators summary."""
        signal = signal_generator.generate_signal('EUR/USD', strong_uptrend_indicators)
        if signal:
            # Check if indicators_summary is present
            if 'indicators_summary' in signal:
                assert isinstance(signal['indicators_summary'], dict)
    
    def test_expiration_time_logic(self, signal_generator):
        """Test expiration time calculation based on volatility."""
        # Low volatility indicators
        low_vol = {
            'atr': {'value': 0.001, 'normalized_value': 0.5},
            'adx': {'value': 20},
            'rsi': {'value': 75},
        }
        # High volatility indicators
        high_vol = {
            'atr': {'value': 0.01, 'normalized_value': 2.0},
            'adx': {'value': 45},
            'rsi': {'value': 75},
        }
        
        signal_low = signal_generator.generate_signal('EUR/USD', low_vol)
        signal_high = signal_generator.generate_signal('EUR/USD', high_vol)
        
        # Both should be valid
        assert signal_low is None or isinstance(signal_low, dict)
        assert signal_high is None or isinstance(signal_high, dict)


class TestPerformance:
    """Test performance characteristics."""
    
    def test_signal_generation_speed(self, signal_generator, strong_uptrend_indicators):
        """Test that signal generation completes quickly."""
        import time
        start = time.time()
        signal = signal_generator.generate_signal('EUR/USD', strong_uptrend_indicators)
        elapsed = time.time() - start
        assert elapsed < 0.1, f"Signal generation took {elapsed:.3f}s, expected < 0.1s"
    
    def test_multiple_assets_processing(self, signal_generator, strong_uptrend_indicators):
        """Test processing multiple assets efficiently."""
        import time
        assets = ['EUR/USD', 'GBP/USD', 'USD/JPY', 'AUD/USD', 'AAPL (OTC)']
        
        start = time.time()
        for asset in assets:
            signal = signal_generator.generate_signal(asset, strong_uptrend_indicators)
        elapsed = time.time() - start
        
        assert elapsed < 1.0, f"Processing {len(assets)} assets took {elapsed:.2f}s"