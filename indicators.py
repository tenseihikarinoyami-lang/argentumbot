"""
Technical Indicators Module
Calculates various technical indicators for trading signal generation.

Type Hints: Phase 3 Implementation
- All methods have complete type annotations
- Dictionary returns are properly typed with TypedDict where applicable
- Pandas operations maintain type safety
"""

from typing import Dict, Optional, Tuple, Any
import pandas as pd
import numpy as np

class TechnicalIndicators:
    """Calculates technical indicators from OHLCV candlestick data."""
    
    def __init__(self, config: Dict[str, Any]) -> None:
        """
        Initialize with trading configuration.
        
        Args:
            config: Configuration dictionary containing indicator parameters
        """
        self.config = config
    
    def calculate_all(self, df: pd.DataFrame) -> Optional[Dict[str, Any]]:
        """
        Calculate all technical indicators for the given dataframe.
        
        Args:
            df: DataFrame with columns ['open', 'high', 'low', 'close', 'volume']
        
        Returns:
            Dictionary with all calculated indicators, or None if insufficient data
        """
        if len(df) < 50:
            return None
        
        indicators = {}
        
        indicators['close_price'] = float(df['close'].iloc[-1])
        indicators['prev_close_price'] = float(df['close'].iloc[-2])
        indicators['high_price'] = float(df['high'].iloc[-1])
        indicators['low_price'] = float(df['low'].iloc[-1])
        indicators['rsi'] = self.calculate_rsi(df)
        indicators['macd'] = self.calculate_macd(df)
        indicators['bollinger'] = self.calculate_bollinger_bands(df)
        indicators['ema'] = self.calculate_ema(df)
        indicators['stochastic'] = self.calculate_stochastic(df)
        indicators['atr'] = self.calculate_atr(df)
        indicators['adx'] = self.calculate_adx(df)
        indicators['obv'] = self.calculate_obv(df)
        indicators['ichimoku'] = self.calculate_ichimoku(df)
        indicators['candle_ratio'] = self.calculate_candle_ratio(df)
        
        # ✅ NEW: Add SMA200 for trend filtering
        sma_200 = self.calculate_sma(df, period=200)
        indicators['sma_200'] = sma_200
        
        return indicators
    
    def calculate_rsi(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Calculate Relative Strength Index (RSI).
        
        Args:
            df: OHLCV DataFrame
        
        Returns:
            Dictionary with RSI value, prev value, overbought/oversold flags, and signal
        """
        period = self.config['indicators']['rsi_period']
        
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        current_rsi = rsi.iloc[-1]
        prev_rsi = rsi.iloc[-2] if len(rsi) > 1 else 50
        
        return {
            'value': float(current_rsi),
            'prev_value': float(prev_rsi),
            'overbought': current_rsi > self.config['indicators']['rsi_overbought'],
            'oversold': current_rsi < self.config['indicators']['rsi_oversold'],
            'signal': 'sell' if current_rsi > 70 else 'buy' if current_rsi < 30 else 'neutral'
        }
    
    def calculate_macd(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Calculate MACD (Moving Average Convergence Divergence).
        
        Args:
            df: OHLCV DataFrame
        
        Returns:
            Dictionary with MACD line, signal line, histogram, and crossover signals
        """
        fast = self.config['indicators']['macd_fast']
        slow = self.config['indicators']['macd_slow']
        signal_period = self.config['indicators']['macd_signal']
        
        ema_fast = df['close'].ewm(span=fast, adjust=False).mean()
        ema_slow = df['close'].ewm(span=slow, adjust=False).mean()
        
        macd_line = ema_fast - ema_slow
        signal_line = macd_line.ewm(span=signal_period, adjust=False).mean()
        histogram = macd_line - signal_line
        
        current_macd = macd_line.iloc[-1]
        current_signal = signal_line.iloc[-1]
        current_histogram = histogram.iloc[-1]
        prev_histogram = histogram.iloc[-2] if len(histogram) > 1 else 0
        
        return {
            'macd': float(current_macd),
            'signal': float(current_signal),
            'histogram': float(current_histogram),
            'bullish_cross': current_macd > current_signal and prev_histogram < 0,
            'bearish_cross': current_macd < current_signal and prev_histogram > 0,
            'trend': 'bullish' if current_histogram > 0 else 'bearish'
        }
    
    def calculate_bollinger_bands(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Calculate Bollinger Bands.
        
        Args:
            df: OHLCV DataFrame
        
        Returns:
            Dictionary with upper/middle/lower bands and signals
        """
        period = self.config['indicators']['bb_period']
        std_dev = self.config['indicators']['bb_std']
        
        middle = df['close'].rolling(window=period).mean()
        std = df['close'].rolling(window=period).std()
        
        upper = middle + (std * std_dev)
        lower = middle - (std * std_dev)
        
        current_price = df['close'].iloc[-1]
        current_upper = upper.iloc[-1]
        current_middle = middle.iloc[-1]
        current_lower = lower.iloc[-1]
        prev_upper = upper.iloc[-2] if len(upper) > 1 else current_upper
        prev_lower = lower.iloc[-2] if len(lower) > 1 else current_lower
        
        bb_width = (current_upper - current_lower) / current_middle * 100 if current_middle != 0 else 0
        
        return {
            'upper': float(current_upper),
            'middle': float(current_middle),
            'lower': float(current_lower),
            'prev_upper': float(prev_upper),
            'prev_lower': float(prev_lower),
            'width': float(bb_width),
            'price_position': float((current_price - current_lower) / (current_upper - current_lower)) if (current_upper != current_lower) else 0.5,
            'signal': 'buy' if current_price < current_lower else 'sell' if current_price > current_upper else 'neutral'
        }
    
    def calculate_ema(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Calculate Exponential Moving Averages (EMA).
        
        Args:
            df: OHLCV DataFrame
        
        Returns:
            Dictionary with EMA values, trend, and signal
        """
        periods = self.config['indicators']['ema_periods']
        emas = {}
        
        for period in periods:
            ema = df['close'].ewm(span=period, adjust=False).mean()
            emas[f'ema_{period}'] = float(ema.iloc[-1])
        
        current_price = df['close'].iloc[-1]
        
        trend = 'bullish' if all(current_price > ema for ema in emas.values()) else \
                'bearish' if all(current_price < ema for ema in emas.values()) else 'neutral'
        
        return {
            'values': emas,
            'trend': trend,
            'signal': 'buy' if trend == 'bullish' else 'sell' if trend == 'bearish' else 'neutral'
        }
    
    def calculate_stochastic(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Calculate Stochastic Oscillator.
        
        Args:
            df: OHLCV DataFrame
        
        Returns:
            Dictionary with K, D values, and overbought/oversold signals
        """
        k_period = self.config['indicators']['stochastic_k']
        d_period = self.config['indicators']['stochastic_d']
        
        low_min = df['low'].rolling(window=k_period).min()
        high_max = df['high'].rolling(window=k_period).max()
        
        k = 100 * ((df['close'] - low_min) / (high_max - low_min))
        d = k.rolling(window=d_period).mean()
        
        current_k = k.iloc[-1]
        current_d = d.iloc[-1]
        
        return {
            'k': float(current_k),
            'd': float(current_d),
            'overbought': current_k > 80,
            'oversold': current_k < 20,
            'signal': 'sell' if current_k > 80 else 'buy' if current_k < 20 else 'neutral'
        }
    
    def calculate_atr(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Calculate Average True Range (ATR).
        
        Args:
            df: OHLCV DataFrame
        
        Returns:
            Dictionary with ATR value, volatility level, and normalized value
        """
        high_low = df['high'] - df['low']
        high_close = np.abs(df['high'] - df['close'].shift())
        low_close = np.abs(df['low'] - df['close'].shift())
        
        ranges = pd.concat([high_low, high_close, low_close], axis=1)
        true_range = np.max(ranges, axis=1)
        atr = true_range.rolling(14).mean()
        
        current_atr = atr.iloc[-1]
        avg_atr = atr.mean()
        atr_sma_5 = atr.rolling(5).mean().iloc[-1] if len(atr) >= 5 else current_atr # Media móvil corta del ATR
        current_price = df['close'].iloc[-1]
        normalized_atr = (current_atr / current_price) * 10000 if current_price > 0 else 0
        
        return {
            'value': float(current_atr),
            'volatility': 'high' if current_atr > avg_atr else 'low',
            'normalized_value': float(normalized_atr), # Valor en pips/puntos para comparación entre activos
            'volatility_trend': 1 if current_atr > atr_sma_5 else -1 if current_atr < atr_sma_5 else 0 # 1: subiendo, -1: bajando
        }
    
    def calculate_adx(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Calculate Average Directional Index (ADX).
        
        Args:
            df: OHLCV DataFrame
        
        Returns:
            Dictionary with ADX value and trend strength classification
        """
        high = df['high']
        low = df['low']
        close = df['close']
        
        plus_dm = high.diff()
        minus_dm = -low.diff()
        
        plus_dm[plus_dm < 0] = 0
        minus_dm[minus_dm < 0] = 0
        
        tr = pd.concat([high - low, 
                       (high - close.shift()).abs(), 
                       (low - close.shift()).abs()], axis=1).max(axis=1)
        
        atr = tr.rolling(14).mean()
        plus_di = 100 * (plus_dm.rolling(14).mean() / atr)
        minus_di = 100 * (minus_dm.rolling(14).mean() / atr)
        
        dx = (np.abs(plus_di - minus_di) / (plus_di + minus_di)) * 100
        adx = dx.rolling(14).mean()
        
        adx_value = adx.iloc[-1] if len(adx) > 0 and not pd.isna(adx.iloc[-1]) else 0
        
        return {
            'value': float(adx_value),
            'trend_strength': 'strong' if adx_value > 25 else 'weak'
        }

    def calculate_obv(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Calculate On-Balance Volume (OBV) proxy using candle range as volume proxy.
        
        Args:
            df: OHLCV DataFrame
        
        Returns:
            Dictionary with OBV value, trend, and divergence flag
        """
        if 'volume' in df.columns and df['volume'].sum() > 0:
            volume = df['volume']
        else:
            volume = df['high'] - df['low']  # Proxy de volumen

        obv = (np.sign(df['close'].diff()) * volume).fillna(0).cumsum()
        obv_ema = obv.ewm(span=20, adjust=False).mean() # Suavizamos el OBV para ver su tendencia
        
        current_obv = obv.iloc[-1]
        current_obv_ema = obv_ema.iloc[-1]
        
        return {
            'value': float(current_obv),
            'trend': 'bullish' if current_obv > current_obv_ema else 'bearish',
            'divergence': False
        }

    def calculate_ichimoku(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Calculate Ichimoku Cloud (Ichimoku Kinko Hyo).
        
        Args:
            df: OHLCV DataFrame
        
        Returns:
            Dictionary with Ichimoku components and trend classification
        """
        if len(df) < 52:
            return {
                'tenkan_sen': 0.0,
                'kijun_sen': 0.0,
                'senkou_a': 0.0,
                'senkou_b': 0.0,
                'trend': 'neutral',
                'cloud_color': 'neutral'
            }

        high9 = df['high'].rolling(window=9).max()
        low9 = df['low'].rolling(window=9).min()
        tenkan_sen = (high9 + low9) / 2

        high26 = df['high'].rolling(window=26).max()
        low26 = df['low'].rolling(window=26).min()
        kijun_sen = (high26 + low26) / 2

        senkou_span_a = (tenkan_sen + kijun_sen) / 2
        high52 = df['high'].rolling(window=52).max()
        low52 = df['low'].rolling(window=52).min()
        senkou_span_b = (high52 + low52) / 2
        
        current_price = df['close'].iloc[-1]
        # Usar la nube que ya está formada (26 períodos atrás) para la comparación actual
        current_span_a = senkou_span_a.iloc[-26] if len(senkou_span_a) > 26 else senkou_span_a.iloc[-1]
        current_span_b = senkou_span_b.iloc[-26] if len(senkou_span_b) > 26 else senkou_span_b.iloc[-1]

        # Lógica de tendencia más clara
        above_cloud = current_price > max(current_span_a, current_span_b)
        below_cloud = current_price < min(current_span_a, current_span_b)

        if above_cloud:
            trend = 'bullish'
        elif below_cloud:
            trend = 'bearish'
        else: # Dentro de la nube
            trend = 'neutral'

        return {
            'tenkan_sen': float(tenkan_sen.iloc[-1]),
            'kijun_sen': float(kijun_sen.iloc[-1]),
            'senkou_a': float(current_span_a),
            'senkou_b': float(current_span_b),
            'trend': trend, # 'bullish', 'bearish', o 'neutral' (dentro de la nube)
            'cloud_color': 'green' if current_span_a > current_span_b else 'red'
        }

    def calculate_candle_ratio(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Calculate candle body ratio to total range.
        
        Args:
            df: OHLCV DataFrame
        
        Returns:
            Dictionary with candle body ratio
        """
        body = abs(df['close'] - df['open'])
        full_range = df['high'] - df['low']
        # Evitar división por cero si high == low
        ratio = (body / full_range).replace([np.inf, -np.inf], 0).fillna(0)
        return {'value': float(ratio.iloc[-1])}
    
    def calculate_sma(self, df: pd.DataFrame, period: int = 200) -> float:
        """
        Calculate Simple Moving Average.
        
        Args:
            df: OHLCV DataFrame
            period: SMA period (default 200)
        
        Returns:
            Current SMA value
        """
        if len(df) < period:
            # If not enough data, return current close price as fallback
            return float(df['close'].iloc[-1])
        
        sma = df['close'].rolling(window=period).mean()
        return float(sma.iloc[-1])
