"""
Trend Validator - Ensures CALL/PUT operations match market trend
Prevents executing CALL when trend is DOWN and vice versa
"""

import logging
from typing import Dict, Optional, Tuple
from logger_config import setup_logger
import numpy as np

logger = setup_logger(__name__)


class TrendValidator:
    """
    Validates that trading signals align with actual market trends.
    Prevents mismatched operations (e.g., CALL when trend is DOWN).
    """
    
    def __init__(self):
        """Initialize trend validator."""
        self.min_points_for_trend = 5  # Minimum candles to establish a trend
    
    def calculate_trend_direction(self, df: 'pd.DataFrame', lookback_periods: int = 20) -> Tuple[str, float]:
        """
        Calculate trend direction from price data.
        
        Args:
            df: DataFrame with OHLC data
            lookback_periods: Number of periods to analyze
            
        Returns:
            Tuple of (trend_direction: str, trend_strength: float)
            trend_direction: 'UP', 'DOWN', or 'NEUTRAL'
            trend_strength: 0.0 to 1.0 (confidence level)
        """
        if df is None or df.empty or len(df) < self.min_points_for_trend:
            return 'NEUTRAL', 0.0
        
        try:
            # Use last lookback periods
            recent_data = df.tail(lookback_periods)
            
            # Calculate multiple trend indicators
            trend_sma = self._trend_from_sma(recent_data)
            trend_slope = self._trend_from_slope(recent_data)
            trend_higher_lows = self._trend_from_higher_lows(recent_data)
            
            # Weighted voting: SMA(50%), Slope(30%), Higher Lows(20%)
            trend_score = (
                trend_sma[1] * 0.5 +
                trend_slope[1] * 0.3 +
                trend_higher_lows[1] * 0.2
            )
            
            # Determine trend direction
            if trend_score > 0.55:
                trend_direction = 'UP'
            elif trend_score < 0.45:
                trend_direction = 'DOWN'
            else:
                trend_direction = 'NEUTRAL'
            
            # Confidence is absolute deviation from 0.5
            confidence = abs(trend_score - 0.5) * 2
            
            logger.debug(
                f"[TREND] Trend calculation: SMA={trend_sma[0]}({trend_sma[1]:.2f}), "
                f"Slope={trend_slope[0]}({trend_slope[1]:.2f}), "
                f"HL={trend_higher_lows[0]}({trend_higher_lows[1]:.2f}) => "
                f"{trend_direction}({confidence:.2f})"
            )
            
            return trend_direction, confidence
        
        except Exception as e:
            logger.error(f"[TREND] Error calculating trend: {e}")
            return 'NEUTRAL', 0.0
    
    def _trend_from_sma(self, df: 'pd.DataFrame') -> Tuple[str, float]:
        """
        Determine trend from Simple Moving Average.
        
        Returns:
            Tuple of (trend_str, trend_score_0_to_1)
        """
        try:
            if len(df) < 2:
                return 'NEUTRAL', 0.5
            
            # Calculate short and long SMAs
            sma_short = df['close'].tail(5).mean()
            sma_long = df['close'].tail(20).mean() if len(df) >= 20 else df['close'].mean()
            current = df['close'].iloc[-1]
            
            # Short SMA above Long SMA = UP
            # Short SMA below Long SMA = DOWN
            if sma_short > sma_long:
                # UP trend - current should be above short SMA for confirmation
                if current > sma_short:
                    score = 0.7  # Strong UP
                else:
                    score = 0.55  # Weak UP
                return 'UP', score
            else:
                # DOWN trend
                if current < sma_short:
                    score = 0.3  # Strong DOWN
                else:
                    score = 0.45  # Weak DOWN
                return 'DOWN', score
        
        except Exception as e:
            logger.debug(f"[TREND] SMA calculation error: {e}")
            return 'NEUTRAL', 0.5
    
    def _trend_from_slope(self, df: 'pd.DataFrame') -> Tuple[str, float]:
        """
        Determine trend from price slope.
        
        Returns:
            Tuple of (trend_str, trend_score_0_to_1)
        """
        try:
            if len(df) < 2:
                return 'NEUTRAL', 0.5
            
            closes = df['close'].values
            x = np.arange(len(closes))
            
            # Linear regression slope
            slope = np.polyfit(x, closes, 1)[0]
            current_close = closes[-1]
            prev_close = closes[-2]
            
            # Normalize slope to 0-1 scale
            price_range = closes.max() - closes.min() if closes.max() != closes.min() else current_close
            normalized_slope = slope / price_range * 100 if price_range > 0 else 0
            
            if slope > 0 and current_close > prev_close:
                score = 0.6  # UP
                return 'UP', score
            elif slope < 0 and current_close < prev_close:
                score = 0.4  # DOWN
                return 'DOWN', score
            else:
                return 'NEUTRAL', 0.5
        
        except Exception as e:
            logger.debug(f"[TREND] Slope calculation error: {e}")
            return 'NEUTRAL', 0.5
    
    def _trend_from_higher_lows(self, df: 'pd.DataFrame') -> Tuple[str, float]:
        """
        Determine trend from higher lows / lower highs pattern.
        
        Returns:
            Tuple of (trend_str, trend_score_0_to_1)
        """
        try:
            if len(df) < 3:
                return 'NEUTRAL', 0.5
            
            lows = df['low'].values
            highs = df['high'].values
            
            # Check for higher lows (UP trend indicator)
            higher_lows = sum([lows[i] > lows[i-1] for i in range(1, len(lows))])
            higher_lows_ratio = higher_lows / (len(lows) - 1)
            
            # Check for lower highs (DOWN trend indicator)
            lower_highs = sum([highs[i] < highs[i-1] for i in range(1, len(highs))])
            lower_highs_ratio = lower_highs / (len(highs) - 1)
            
            if higher_lows_ratio > lower_highs_ratio:
                score = 0.5 + (higher_lows_ratio / 2)  # 0.5 to 1.0 range
                return 'UP', score
            else:
                score = 0.5 - (lower_highs_ratio / 2)  # 0.0 to 0.5 range
                return 'DOWN', score
        
        except Exception as e:
            logger.debug(f"[TREND] Higher Lows calculation error: {e}")
            return 'NEUTRAL', 0.5
    
    def validate_signal_direction(self, signal_direction: str, market_trend: str, 
                                  trend_confidence: float) -> Tuple[bool, str]:
        """
        Validate if signal direction matches market trend.
        ✅ CRITICAL FIX: REJECT operations that go against strong trends
        
        Args:
            signal_direction: Signal direction ('CALL' or 'PUT')
            market_trend: Market trend ('UP', 'DOWN', 'NEUTRAL')
            trend_confidence: Confidence in trend (0.0-1.0)
            
        Returns:
            Tuple of (is_valid: bool, reason: str)
        """
        signal_direction = signal_direction.upper()
        market_trend = market_trend.upper()
        
        # NEUTRAL trend = always OK
        if market_trend == 'NEUTRAL':
            return True, f"Market is NEUTRAL, {signal_direction} allowed"
        
        # UP trend with CALL = GOOD
        if market_trend == 'UP' and signal_direction == 'CALL':
            return True, f"✅ CALL matches UP trend (confidence: {trend_confidence:.0%})"
        
        # DOWN trend with PUT = GOOD
        if market_trend == 'DOWN' and signal_direction == 'PUT':
            return True, f"✅ PUT matches DOWN trend (confidence: {trend_confidence:.0%})"
        
        # ✅ CRITICAL FIX: REJECT mismatches with high confidence
        # A DOWN trend with high confidence should NEVER allow CALL
        # A UP trend with high confidence should NEVER allow PUT
        if trend_confidence >= 0.55:
            return False, (
                f"❌ REJECTED: {signal_direction} DOES NOT match {market_trend} trend "
                f"(confidence: {trend_confidence:.0%}) - Would lose money"
            )
        
        # Low confidence trend = MARGINAL allowed but highly warned
        if trend_confidence > 0.45:
            return False, (
                f"❌ STILL REJECTED: {signal_direction} vs {market_trend} trend "
                f"(confidence: {trend_confidence:.0%}) - Risk too high even with low confidence"
            )
        
        # Only allow extreme counter-trend if trend is basically random (<45%)
        return True, (
            f"⚠️ {signal_direction} signal in {market_trend} trend but trend confidence very low "
            f"({trend_confidence:.0%}) - proceeding cautiously"
        )
    
    def get_recommended_direction(self, market_trend: str) -> str:
        """
        Get the recommended trade direction for current market trend.
        
        Args:
            market_trend: Market trend ('UP', 'DOWN', 'NEUTRAL')
            
        Returns:
            Recommended direction: 'CALL', 'PUT', or None
        """
        market_trend = market_trend.upper()
        
        if market_trend == 'UP':
            return 'CALL'
        elif market_trend == 'DOWN':
            return 'PUT'
        else:
            return None  # No recommendation for NEUTRAL
    
    def verify_candle_structure(self, df: 'pd.DataFrame') -> Dict[str, any]:
        """
        Verify candle structure for quality assessment.
        
        Args:
            df: DataFrame with OHLC data
            
        Returns:
            Dictionary with structure analysis
        """
        if df is None or df.empty or len(df) < 1:
            return {'valid': False, 'reason': 'Empty dataframe'}
        
        try:
            latest_candle = df.iloc[-1]
            
            # Check if candle has valid OHLC
            if (latest_candle['open'] <= 0 or latest_candle['close'] <= 0 or
                latest_candle['high'] <= 0 or latest_candle['low'] <= 0):
                return {'valid': False, 'reason': 'Invalid OHLC values'}
            
            # Check candle structure
            high = latest_candle['high']
            low = latest_candle['low']
            open_price = latest_candle['open']
            close = latest_candle['close']
            
            # Candle body size (relative to candle range)
            candle_range = high - low
            body_size = abs(close - open_price)
            body_ratio = body_size / candle_range if candle_range > 0 else 0
            
            # Wicks analysis
            upper_wick = high - max(open_price, close)
            lower_wick = min(open_price, close) - low
            
            analysis = {
                'valid': True,
                'body_ratio': body_ratio,
                'upper_wick': upper_wick,
                'lower_wick': lower_wick,
                'candle_range': candle_range,
                'is_bullish': close > open_price,
                'is_bearish': close < open_price,
                'is_doji': body_ratio < 0.1,  # Small body = doji
                'quality': 'good' if 0.3 < body_ratio < 0.9 else 'weak'
            }
            
            return analysis
        
        except Exception as e:
            logger.error(f"[TREND] Candle structure error: {e}")
            return {'valid': False, 'reason': str(e)}
