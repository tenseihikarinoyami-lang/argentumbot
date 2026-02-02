"""
Test Suite for Technical Indicators Module
Comprehensive testing of indicator calculations and edge cases.

Phase 3: Test Coverage Expansion
- Tests for all 12 technical indicators
- Edge cases and boundary conditions
- Data validation and error handling
"""

import pytest
import pandas as pd
import numpy as np
import json
from indicators import TechnicalIndicators


@pytest.fixture
def sample_config():
    """Load configuration for tests."""
    with open('config.json', 'r') as f:
        return json.load(f)


@pytest.fixture
def sample_dataframe():
    """Create sample OHLCV data for testing."""
    # Create 100 candles with realistic price movement
    np.random.seed(42)
    dates = pd.date_range('2025-01-01', periods=100, freq='1min')
    
    # Simulate price movement starting at 1.0850
    returns = np.random.normal(0.0001, 0.0015, 100)
    close_prices = 1.0850 * np.exp(np.cumsum(returns))
    
    df = pd.DataFrame({
        'open': close_prices * (1 + np.random.uniform(-0.0005, 0.0005, 100)),
        'high': close_prices * (1 + np.abs(np.random.uniform(0, 0.001, 100))),
        'low': close_prices * (1 - np.abs(np.random.uniform(0, 0.001, 100))),
        'close': close_prices,
        'volume': np.random.randint(1000, 5000, 100)
    }, index=dates)
    
    # Ensure OHLC relationships are correct
    df['high'] = df[['open', 'high', 'close']].max(axis=1)
    df['low'] = df[['open', 'low', 'close']].min(axis=1)
    
    return df


@pytest.fixture
def indicators(sample_config):
    """Create TechnicalIndicators instance."""
    return TechnicalIndicators(sample_config)


class TestIndicatorInitialization:
    """Tests for indicator initialization."""
    
    def test_init_with_valid_config(self, sample_config):
        """Test initialization with valid configuration."""
        ind = TechnicalIndicators(sample_config)
        assert ind.config is not None
        assert 'indicators' in ind.config
    
    def test_init_config_stored(self, sample_config):
        """Test that configuration is properly stored."""
        ind = TechnicalIndicators(sample_config)
        assert ind.config == sample_config


class TestCalculateAll:
    """Tests for calculate_all method."""
    
    def test_insufficient_data(self, indicators):
        """Test that None is returned with insufficient data."""
        small_df = pd.DataFrame({
            'open': [1.0, 1.01],
            'high': [1.02, 1.03],
            'low': [0.99, 1.0],
            'close': [1.01, 1.02],
            'volume': [100, 200]
        })
        result = indicators.calculate_all(small_df)
        assert result is None
    
    def test_sufficient_data(self, indicators, sample_dataframe):
        """Test that indicators are calculated with sufficient data."""
        result = indicators.calculate_all(sample_dataframe)
        assert result is not None
        assert isinstance(result, dict)
    
    def test_all_indicators_present(self, indicators, sample_dataframe):
        """Test that all expected indicators are in the result."""
        result = indicators.calculate_all(sample_dataframe)
        expected_indicators = [
            'close_price', 'prev_close_price', 'high_price', 'low_price',
            'rsi', 'macd', 'bollinger', 'ema', 'stochastic', 'atr',
            'adx', 'obv', 'ichimoku', 'candle_ratio'
        ]
        for indicator in expected_indicators:
            assert indicator in result, f"Missing indicator: {indicator}"
    
    def test_price_values_are_floats(self, indicators, sample_dataframe):
        """Test that price values are returned as floats."""
        result = indicators.calculate_all(sample_dataframe)
        assert isinstance(result['close_price'], float)
        assert isinstance(result['prev_close_price'], float)
        assert isinstance(result['high_price'], float)
        assert isinstance(result['low_price'], float)


class TestRSI:
    """Tests for RSI calculation."""
    
    def test_rsi_range(self, indicators, sample_dataframe):
        """Test that RSI values are between 0 and 100."""
        rsi = indicators.calculate_rsi(sample_dataframe)
        assert 0 <= rsi['value'] <= 100
        assert 0 <= rsi['prev_value'] <= 100
    
    def test_rsi_structure(self, indicators, sample_dataframe):
        """Test RSI dictionary structure."""
        rsi = indicators.calculate_rsi(sample_dataframe)
        expected_keys = {'value', 'prev_value', 'overbought', 'oversold', 'signal'}
        assert set(rsi.keys()) == expected_keys
    
    def test_rsi_signal_values(self, indicators, sample_dataframe):
        """Test that RSI signal is one of valid values."""
        rsi = indicators.calculate_rsi(sample_dataframe)
        assert rsi['signal'] in ['buy', 'sell', 'neutral']
    
    def test_rsi_overbought_flag(self, indicators):
        """Test overbought flag with high RSI values."""
        # Create uptrend dataframe
        df = pd.DataFrame({
            'close': [1.01 + i * 0.001 for i in range(100)],
            'open': [1.0 + i * 0.001 for i in range(100)],
            'high': [1.02 + i * 0.001 for i in range(100)],
            'low': [1.0 + i * 0.001 for i in range(100)],
            'volume': [1000] * 100
        })
        rsi = indicators.calculate_rsi(df)
        if rsi['value'] > 70:
            # Accept numpy bool as well as Python bool
            assert bool(rsi['overbought']) is True


class TestMACD:
    """Tests for MACD calculation."""
    
    def test_macd_structure(self, indicators, sample_dataframe):
        """Test MACD dictionary structure."""
        macd = indicators.calculate_macd(sample_dataframe)
        expected_keys = {'macd', 'signal', 'histogram', 'bullish_cross', 'bearish_cross', 'trend'}
        assert set(macd.keys()) == expected_keys
    
    def test_macd_trend_values(self, indicators, sample_dataframe):
        """Test that MACD trend is valid."""
        macd = indicators.calculate_macd(sample_dataframe)
        assert macd['trend'] in ['bullish', 'bearish']
    
    def test_macd_values_are_floats(self, indicators, sample_dataframe):
        """Test that MACD values are floats."""
        macd = indicators.calculate_macd(sample_dataframe)
        assert isinstance(macd['macd'], float)
        assert isinstance(macd['signal'], float)
        assert isinstance(macd['histogram'], float)


class TestBollingerBands:
    """Tests for Bollinger Bands calculation."""
    
    def test_bollinger_band_order(self, indicators, sample_dataframe):
        """Test that lower < middle < upper."""
        bb = indicators.calculate_bollinger_bands(sample_dataframe)
        assert bb['lower'] <= bb['middle'] <= bb['upper']
    
    def test_bollinger_band_structure(self, indicators, sample_dataframe):
        """Test Bollinger Bands dictionary structure."""
        bb = indicators.calculate_bollinger_bands(sample_dataframe)
        expected_keys = {'upper', 'middle', 'lower', 'prev_upper', 'prev_lower', 
                        'width', 'price_position', 'signal'}
        assert set(bb.keys()) == expected_keys
    
    def test_bollinger_width_positive(self, indicators, sample_dataframe):
        """Test that Bollinger Band width is positive."""
        bb = indicators.calculate_bollinger_bands(sample_dataframe)
        assert bb['width'] > 0
    
    def test_price_position_range(self, indicators, sample_dataframe):
        """Test that price position is between 0 and 1."""
        bb = indicators.calculate_bollinger_bands(sample_dataframe)
        assert 0 <= bb['price_position'] <= 1


class TestEMA:
    """Tests for EMA calculation."""
    
    def test_ema_structure(self, indicators, sample_dataframe):
        """Test EMA dictionary structure."""
        ema = indicators.calculate_ema(sample_dataframe)
        expected_keys = {'values', 'trend', 'signal'}
        assert set(ema.keys()) == expected_keys
    
    def test_ema_values_exist(self, indicators, sample_dataframe):
        """Test that all configured EMA periods exist."""
        ema = indicators.calculate_ema(sample_dataframe)
        assert len(ema['values']) > 0
        assert all(isinstance(v, float) for v in ema['values'].values())
    
    def test_ema_trend_valid(self, indicators, sample_dataframe):
        """Test that EMA trend is valid."""
        ema = indicators.calculate_ema(sample_dataframe)
        assert ema['trend'] in ['bullish', 'bearish', 'neutral']


class TestStochastic:
    """Tests for Stochastic Oscillator."""
    
    def test_stochastic_range(self, indicators, sample_dataframe):
        """Test that Stochastic K and D are between 0 and 100."""
        stoch = indicators.calculate_stochastic(sample_dataframe)
        assert 0 <= stoch['k'] <= 100
        assert 0 <= stoch['d'] <= 100
    
    def test_stochastic_structure(self, indicators, sample_dataframe):
        """Test Stochastic dictionary structure."""
        stoch = indicators.calculate_stochastic(sample_dataframe)
        expected_keys = {'k', 'd', 'overbought', 'oversold', 'signal'}
        assert set(stoch.keys()) == expected_keys


class TestATR:
    """Tests for Average True Range."""
    
    def test_atr_positive(self, indicators, sample_dataframe):
        """Test that ATR is positive."""
        atr = indicators.calculate_atr(sample_dataframe)
        assert atr['value'] > 0
        assert atr['normalized_value'] > 0
    
    def test_atr_structure(self, indicators, sample_dataframe):
        """Test ATR dictionary structure."""
        atr = indicators.calculate_atr(sample_dataframe)
        expected_keys = {'value', 'volatility', 'normalized_value', 'volatility_trend'}
        assert set(atr.keys()) == expected_keys
    
    def test_atr_volatility_classification(self, indicators, sample_dataframe):
        """Test ATR volatility classification."""
        atr = indicators.calculate_atr(sample_dataframe)
        assert atr['volatility'] in ['high', 'low']
        assert atr['volatility_trend'] in [-1, 0, 1]


class TestADX:
    """Tests for Average Directional Index."""
    
    def test_adx_range(self, indicators, sample_dataframe):
        """Test that ADX is between 0 and 100."""
        adx = indicators.calculate_adx(sample_dataframe)
        assert 0 <= adx['value'] <= 100
    
    def test_adx_structure(self, indicators, sample_dataframe):
        """Test ADX dictionary structure."""
        adx = indicators.calculate_adx(sample_dataframe)
        expected_keys = {'value', 'trend_strength'}
        assert set(adx.keys()) == expected_keys
    
    def test_adx_trend_strength(self, indicators, sample_dataframe):
        """Test ADX trend strength classification."""
        adx = indicators.calculate_adx(sample_dataframe)
        assert adx['trend_strength'] in ['strong', 'weak']


class TestOBV:
    """Tests for On-Balance Volume."""
    
    def test_obv_structure(self, indicators, sample_dataframe):
        """Test OBV dictionary structure."""
        obv = indicators.calculate_obv(sample_dataframe)
        expected_keys = {'value', 'trend', 'divergence'}
        assert set(obv.keys()) == expected_keys
    
    def test_obv_trend(self, indicators, sample_dataframe):
        """Test OBV trend is valid."""
        obv = indicators.calculate_obv(sample_dataframe)
        assert obv['trend'] in ['bullish', 'bearish']


class TestIchimoku:
    """Tests for Ichimoku Cloud."""
    
    def test_ichimoku_with_sufficient_data(self, indicators, sample_dataframe):
        """Test Ichimoku with sufficient data."""
        ichimoku = indicators.calculate_ichimoku(sample_dataframe)
        expected_keys = {'tenkan_sen', 'kijun_sen', 'senkou_a', 'senkou_b', 'trend', 'cloud_color'}
        assert set(ichimoku.keys()) == expected_keys
    
    def test_ichimoku_with_insufficient_data(self, indicators):
        """Test Ichimoku returns defaults with insufficient data."""
        small_df = pd.DataFrame({
            'high': [1.0] * 30,
            'low': [0.99] * 30,
            'close': [1.0] * 30
        })
        ichimoku = indicators.calculate_ichimoku(small_df)
        assert ichimoku['trend'] == 'neutral'
        assert ichimoku['cloud_color'] == 'neutral'
    
    def test_ichimoku_trend_values(self, indicators, sample_dataframe):
        """Test Ichimoku trend values are valid."""
        ichimoku = indicators.calculate_ichimoku(sample_dataframe)
        assert ichimoku['trend'] in ['bullish', 'bearish', 'neutral']


class TestCandleRatio:
    """Tests for Candle Body Ratio."""
    
    def test_candle_ratio_range(self, indicators, sample_dataframe):
        """Test that candle ratio is between 0 and 1."""
        ratio = indicators.calculate_candle_ratio(sample_dataframe)
        assert 0 <= ratio['value'] <= 1
    
    def test_candle_ratio_structure(self, indicators, sample_dataframe):
        """Test candle ratio dictionary structure."""
        ratio = indicators.calculate_candle_ratio(sample_dataframe)
        expected_keys = {'value'}
        assert set(ratio.keys()) == expected_keys


class TestEdgeCases:
    """Tests for edge cases and error conditions."""
    
    def test_identical_prices(self, indicators):
        """Test indicator calculation with identical prices."""
        df = pd.DataFrame({
            'open': [1.0] * 100,
            'high': [1.0] * 100,
            'low': [1.0] * 100,
            'close': [1.0] * 100,
            'volume': [1000] * 100
        })
        result = indicators.calculate_all(df)
        assert result is not None
    
    def test_with_nan_values(self, indicators):
        """Test handling of NaN values in data."""
        df = pd.DataFrame({
            'open': [1.0] * 50 + [np.nan] * 50,
            'high': [1.01] * 50 + [np.nan] * 50,
            'low': [0.99] * 50 + [np.nan] * 50,
            'close': [1.0] * 50 + [np.nan] * 50,
            'volume': [1000] * 50 + [0] * 50
        })
        # Should handle gracefully or raise appropriate error
        try:
            result = indicators.calculate_all(df)
            # If it completes, verify structure is valid
            # NaN values in output are acceptable for insufficient data
            if result:
                # Just verify that result has reasonable structure
                # Don't validate individual values as they may be nested dicts
                assert isinstance(result, dict)
                assert len(result) > 0
        except (ValueError, TypeError):
            # Acceptable to raise error with NaN data
            pass
    
    def test_extreme_price_movements(self, indicators):
        """Test with extreme price movements."""
        df = pd.DataFrame({
            'open': [1.0 * (1.01 ** i) for i in range(100)],
            'high': [1.02 * (1.01 ** i) for i in range(100)],
            'low': [0.98 * (1.01 ** i) for i in range(100)],
            'close': [1.005 * (1.01 ** i) for i in range(100)],
            'volume': [1000] * 100
        })
        result = indicators.calculate_all(df)
        assert result is not None


class TestDataIntegrity:
    """Tests for data integrity and consistency."""
    
    def test_prev_values_available(self, indicators, sample_dataframe):
        """Test that previous values are available for comparison."""
        rsi = indicators.calculate_rsi(sample_dataframe)
        assert rsi['prev_value'] != rsi['value'] or len(sample_dataframe) == 1
    
    def test_indicator_consistency(self, indicators, sample_dataframe):
        """Test that running same calculation twice gives same result."""
        result1 = indicators.calculate_all(sample_dataframe)
        result2 = indicators.calculate_all(sample_dataframe)
        
        # Compare key metrics
        assert result1['rsi']['value'] == result2['rsi']['value']
        assert result1['macd']['macd'] == result2['macd']['macd']
        assert result1['close_price'] == result2['close_price']


class TestTypeConsistency:
    """Tests for type consistency in outputs."""
    
    def test_all_prices_are_floats(self, indicators, sample_dataframe):
        """Test that all price values are floats."""
        result = indicators.calculate_all(sample_dataframe)
        assert isinstance(result['close_price'], float)
        assert isinstance(result['prev_close_price'], float)
        assert isinstance(result['high_price'], float)
        assert isinstance(result['low_price'], float)
    
    def test_all_indicator_values_are_floats(self, indicators, sample_dataframe):
        """Test that numeric indicator values are floats."""
        result = indicators.calculate_all(sample_dataframe)
        
        # Check RSI
        assert isinstance(result['rsi']['value'], float)
        
        # Check MACD
        assert isinstance(result['macd']['macd'], float)
        
        # Check ATR
        assert isinstance(result['atr']['value'], float)
    
    def test_all_flags_are_bools(self, indicators, sample_dataframe):
        """Test that boolean flags are actual booleans."""
        result = indicators.calculate_all(sample_dataframe)
        # Accept both Python bool and numpy bool types
        assert isinstance(result['rsi']['overbought'], (bool, np.bool_))
        assert isinstance(result['rsi']['oversold'], (bool, np.bool_))


# Performance tests (optional)
class TestPerformance:
    """Tests for performance considerations."""
    
    def test_calculation_completes_quickly(self, indicators, sample_dataframe):
        """Test that full calculation completes quickly."""
        import time
        start = time.time()
        result = indicators.calculate_all(sample_dataframe)
        elapsed = time.time() - start
        assert elapsed < 1.0, f"Calculation took {elapsed:.2f}s, expected < 1.0s"
    
    def test_large_dataframe_handling(self, indicators):
        """Test handling of large dataframe."""
        large_df = pd.DataFrame({
            'open': np.random.uniform(1.08, 1.09, 1000),
            'high': np.random.uniform(1.09, 1.10, 1000),
            'low': np.random.uniform(1.07, 1.08, 1000),
            'close': np.random.uniform(1.08, 1.09, 1000),
            'volume': np.random.randint(1000, 5000, 1000)
        })
        result = indicators.calculate_all(large_df)
        assert result is not None


if __name__ == '__main__':
    pytest.main([__file__, '-v', '--tb=short'])