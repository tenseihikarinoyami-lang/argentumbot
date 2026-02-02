"""
Signal Filtering Engine - Multi-level filtering for high-quality signal generation.

Implements a sophisticated filtering system that scores signals based on multiple factors:
- Trend Validation (30% weight)
- ML Probability (25% weight)
- Volatility Regime (15% weight)
- Asset Historical Performance (20% weight)
- Correlation Validation (10% weight)

This system adapts dynamically based on market conditions and backtested performance.
"""

import logging
from typing import Dict, Any, Tuple, Optional
from datetime import datetime
import numpy as np

logger = logging.getLogger(__name__)


class SignalFilter:
    """Multi-level signal filtering engine with adaptive thresholds."""
    
    # Weight configuration for different signal components
    WEIGHTS = {
        'trend': 0.30,
        'ml_probability': 0.25,
        'volatility': 0.15,
        'asset_performance': 0.20,
        'correlation': 0.10,
    }
    
    # Volatility regime thresholds (ATR-based)
    VOLATILITY_THRESHOLDS = {
        'too_low': 0.3,      # Skip if volatility too low (no movement)
        'too_high': 3.0,     # Skip if volatility too high (erratic)
        'optimal_low': 0.5,
        'optimal_high': 2.5,
    }
    
    # Dynamic threshold adjustment ranges
    THRESHOLD_RANGES = {
        'min': 0.45,
        'max': 0.85,
        'baseline': 0.60,
    }
    
    def __init__(self, database=None, correlation_manager=None, config: Dict[str, Any] = None):
        """
        Initialize signal filter.
        
        Args:
            database: Trading database instance for historical metrics
            correlation_manager: Correlation manager instance
            config: Configuration dictionary
        """
        self.database = database
        self.correlation_manager = correlation_manager
        self.config = config or {}
        
        # Track model accuracy per asset for weighted voting
        self.model_accuracy_history: Dict[str, Dict[str, float]] = {}
        
        logger.info("[FILTER] Signal filtering engine initialized")
    
    def score_signal(self, signal: Dict[str, Any], asset: str, indicators: Dict[str, Any]) -> Tuple[float, Dict[str, Any]]:
        """
        Calculate comprehensive signal score (0-1) based on multiple factors.
        
        Args:
            signal: Signal dictionary
            asset: Asset symbol
            indicators: Technical indicators dictionary
            
        Returns:
            Tuple of (final_score, scoring_breakdown)
        """
        scores = {}
        
        # Level 1: Trend Validation
        trend_score = self._score_trend_validation(signal, indicators)
        scores['trend'] = trend_score
        
        # Level 2: ML Probability
        ml_score = self._score_ml_probability(signal)
        scores['ml_probability'] = ml_score
        
        # Level 3: Volatility Regime
        volatility_score = self._score_volatility_regime(indicators)
        scores['volatility'] = volatility_score
        
        # Level 4: Asset Historical Performance
        perf_score = self._score_asset_performance(asset)
        scores['asset_performance'] = perf_score
        
        # Level 5: Correlation Check
        correlation_score = self._score_correlation_check(signal, asset)
        scores['correlation'] = correlation_score
        
        # Calculate weighted final score
        final_score = (
            scores['trend'] * self.WEIGHTS['trend'] +
            scores['ml_probability'] * self.WEIGHTS['ml_probability'] +
            scores['volatility'] * self.WEIGHTS['volatility'] +
            scores['asset_performance'] * self.WEIGHTS['asset_performance'] +
            scores['correlation'] * self.WEIGHTS['correlation']
        )
        
        # Ensure score is in valid range
        final_score = max(0.0, min(1.0, final_score))
        
        breakdown = {
            'scores': scores,
            'final_score': final_score,
            'timestamp': datetime.now().isoformat(),
            'weights': self.WEIGHTS,
        }
        
        return final_score, breakdown
    
    def _score_trend_validation(self, signal: Dict[str, Any], indicators: Dict[str, Any]) -> float:
        """
        Score trend validation component.
        
        Args:
            signal: Signal dictionary with direction
            indicators: Technical indicators
            
        Returns:
            Score 0-1 (1 = perfect validation, 0 = contradiction)
        """
        try:
            signal_direction = signal.get('direction', 'CALL').upper()
            
            # Extract trend indicators
            adx = indicators.get('ADX', 20)
            ema_trend = indicators.get('EMA_slope', 0)  # positive = uptrend
            price_above_bb = indicators.get('BB_position', 0.5)  # 0.5 = middle, 1 = top
            
            score = 0.5  # Baseline
            
            # Strong uptrend indicators
            if signal_direction == 'CALL':
                # EMA above price = uptrend (positive slope)
                if ema_trend > 0:
                    score += 0.2
                else:
                    score -= 0.1
                
                # Price near top of Bollinger Bands
                if price_above_bb > 0.6:
                    score += 0.2
                elif price_above_bb < 0.4:
                    score -= 0.2
                
                # ADX confirms strong trend
                if adx > 25:
                    score += 0.1
            
            # Strong downtrend indicators
            elif signal_direction == 'PUT':
                # EMA below price = downtrend (negative slope)
                if ema_trend < 0:
                    score += 0.2
                else:
                    score -= 0.1
                
                # Price near bottom of Bollinger Bands
                if price_above_bb < 0.4:
                    score += 0.2
                elif price_above_bb > 0.6:
                    score -= 0.2
                
                # ADX confirms strong trend
                if adx > 25:
                    score += 0.1
            
            return max(0.0, min(1.0, score))
        
        except Exception as e:
            logger.warning(f"[FILTER] Error scoring trend validation: {e}")
            return 0.5  # Neutral score on error
    
    def _score_ml_probability(self, signal: Dict[str, Any]) -> float:
        """
        Score ML probability component.
        
        Args:
            signal: Signal dictionary with ML probability
            
        Returns:
            Score 0-1 (1 = very confident, 0 = very uncertain)
        """
        try:
            ml_prob = signal.get('ml_probability', 0.5)
            
            # Confidence scale:
            # 0.50-0.55: Very uncertain (score 0.1)
            # 0.55-0.65: Uncertain (score 0.3-0.5)
            # 0.65-0.75: Confident (score 0.6-0.8)
            # 0.75+: Very confident (score 0.9-1.0)
            
            if ml_prob < 0.55:
                return (ml_prob - 0.50) * 2.0  # 0-0.1
            elif ml_prob < 0.65:
                return 0.3 + (ml_prob - 0.55) * 2.0  # 0.3-0.5
            elif ml_prob < 0.75:
                return 0.6 + (ml_prob - 0.65) * 2.0  # 0.6-0.8
            else:
                return 0.9 + min((ml_prob - 0.75) * 2.0, 0.1)  # 0.9-1.0
        
        except Exception as e:
            logger.warning(f"[FILTER] Error scoring ML probability: {e}")
            return 0.5
    
    def _score_volatility_regime(self, indicators: Dict[str, Any]) -> float:
        """
        Score volatility regime component.
        
        Skip signals if:
        - ATR < 0.3 (no movement, skip)
        - ATR > 3.0 (erratic, skip)
        
        Reward signals if:
        - 0.5 < ATR < 2.5 (optimal range)
        
        Args:
            indicators: Technical indicators with ATR
            
        Returns:
            Score 0-1 (0 = skip, 1 = perfect volatility)
        """
        try:
            atr = indicators.get('ATR', 1.0)
            atr_sma = indicators.get('ATR_SMA', 1.0) or 1.0
            
            # Normalize ATR against its moving average
            atr_ratio = atr / max(atr_sma, 0.01)
            
            # Too low volatility
            if atr < self.VOLATILITY_THRESHOLDS['too_low']:
                return 0.0  # Skip completely
            
            # Too high volatility
            if atr > self.VOLATILITY_THRESHOLDS['too_high']:
                return 0.0  # Skip completely
            
            # Optimal range
            if self.VOLATILITY_THRESHOLDS['optimal_low'] <= atr <= self.VOLATILITY_THRESHOLDS['optimal_high']:
                return 1.0  # Perfect
            
            # Near optimal - calculate linear score
            if atr < self.VOLATILITY_THRESHOLDS['optimal_low']:
                # Increasing from too_low to optimal_low
                ratio = (atr - self.VOLATILITY_THRESHOLDS['too_low']) / (self.VOLATILITY_THRESHOLDS['optimal_low'] - self.VOLATILITY_THRESHOLDS['too_low'])
                return 0.5 + ratio * 0.5
            
            else:  # Between optimal_high and too_high
                # Decreasing from optimal_high to too_high
                ratio = (self.VOLATILITY_THRESHOLDS['too_high'] - atr) / (self.VOLATILITY_THRESHOLDS['too_high'] - self.VOLATILITY_THRESHOLDS['optimal_high'])
                return 0.5 + ratio * 0.5
        
        except Exception as e:
            logger.warning(f"[FILTER] Error scoring volatility: {e}")
            return 0.5
    
    def _score_asset_performance(self, asset: str) -> float:
        """
        Score asset historical performance.
        
        Recent win rate becomes bonus/penalty:
        - WR > 70%: +0.20
        - WR 60-70%: +0.10
        - WR 50-60%: baseline (0.0)
        - WR < 50%: -0.10
        
        Args:
            asset: Asset symbol
            
        Returns:
            Score 0-1 (1 = excellent performance, 0 = poor performance)
        """
        try:
            if self.database is None:
                return 0.5  # Neutral if no database
            
            # Get last 50 trades for this asset
            recent_wr = self.database.get_asset_win_rate(asset, last_n=50)
            
            if recent_wr is None:
                return 0.5  # Neutral if no data
            
            # Score calculation
            base_score = 0.5  # Baseline
            
            if recent_wr > 0.70:
                bonus = 0.20
            elif recent_wr > 0.60:
                bonus = 0.10
            elif recent_wr > 0.50:
                bonus = 0.0
            else:
                bonus = -0.10
            
            final_score = base_score + bonus
            return max(0.0, min(1.0, final_score))
        
        except Exception as e:
            logger.warning(f"[FILTER] Error scoring asset performance: {e}")
            return 0.5
    
    def _score_correlation_check(self, signal: Dict[str, Any], asset: str) -> float:
        """
        Score correlation validation.
        
        If correlated assets have conflicting signals, reduce score.
        
        Args:
            signal: Signal dictionary
            asset: Asset symbol
            
        Returns:
            Score 0-1 (1 = no correlation conflict, 0 = strong conflict)
        """
        try:
            if self.correlation_manager is None:
                return 1.0  # Perfect score if no correlation manager
            
            signal_direction = signal.get('direction', 'CALL').upper()
            
            # Get correlated assets
            correlations = self.correlation_manager.get_correlated_assets(asset)
            if not correlations:
                return 1.0  # No correlations = no conflict
            
            # Check if correlated assets have conflicting signals
            conflicts = 0
            total = 0
            
            for corr_asset, corr_value in correlations.items():
                if corr_value < 0.3:  # Only strong correlations matter
                    continue
                
                total += 1
                
                # Get expected direction for correlated asset
                if corr_value > 0:  # Positive correlation
                    expected_direction = signal_direction
                else:  # Negative correlation
                    expected_direction = 'PUT' if signal_direction == 'CALL' else 'CALL'
                
                # TODO: Check recent signals for corr_asset
                # For now, assume no conflict
            
            if total == 0:
                return 1.0  # No scoreable correlations
            
            conflict_ratio = conflicts / total if total > 0 else 0
            score = 1.0 - conflict_ratio
            
            return max(0.0, min(1.0, score))
        
        except Exception as e:
            logger.warning(f"[FILTER] Error scoring correlation: {e}")
            return 1.0  # Perfect score on error (don't penalize)
    
    def get_dynamic_threshold(self, database=None) -> float:
        """
        Calculate dynamic threshold based on recent performance.
        
        Adapts threshold based on:
        - Recent win rate
        - Market volatility
        - Model maturity
        
        Args:
            database: Trading database for metrics
            
        Returns:
            Threshold score (0.45-0.85)
        """
        try:
            if database is None:
                return self.THRESHOLD_RANGES['baseline']
            
            recent_wr = database.get_recent_win_rate(last_n=50)
            
            if recent_wr is None:
                return self.THRESHOLD_RANGES['baseline']
            
            # Adjust threshold based on win rate
            if recent_wr > 0.70:
                # Excellent: Be more selective
                threshold = 0.70
            elif recent_wr > 0.65:
                # Good: Slightly selective
                threshold = 0.65
            elif recent_wr > 0.55:
                # Baseline: Normal
                threshold = 0.60
            elif recent_wr > 0.50:
                # Below target: Be less selective
                threshold = 0.50
            else:
                # Poor: Minimum threshold
                threshold = 0.45
            
            # Ensure within valid range
            threshold = max(
                self.THRESHOLD_RANGES['min'],
                min(self.THRESHOLD_RANGES['max'], threshold)
            )
            
            return threshold
        
        except Exception as e:
            logger.warning(f"[FILTER] Error calculating dynamic threshold: {e}")
            return self.THRESHOLD_RANGES['baseline']
    
    def update_model_accuracy(self, model_name: str, asset: str, accuracy: float) -> None:
        """
        Update model accuracy tracking for weighted voting.
        
        Args:
            model_name: Name of the model ('rf', 'xgb', 'lgbm', 'nn')
            asset: Asset symbol
            accuracy: Current accuracy (0-1)
        """
        if asset not in self.model_accuracy_history:
            self.model_accuracy_history[asset] = {}
        
        self.model_accuracy_history[asset][model_name] = accuracy
        logger.debug(f"[FILTER] Updated accuracy for {model_name} on {asset}: {accuracy:.2%}")
    
    def get_model_weight(self, model_name: str, asset: str) -> float:
        """
        Get weight for model based on historical accuracy.
        
        Args:
            model_name: Name of the model
            asset: Asset symbol
            
        Returns:
            Weight for voting (0-1)
        """
        if asset not in self.model_accuracy_history:
            return 0.25  # Equal weight if no history
        
        accuracy = self.model_accuracy_history[asset].get(model_name, 0.5)
        
        # Normalize accuracy to weight (0.5-1.0 accuracy maps to 0.1-1.0 weight)
        if accuracy < 0.5:
            return 0.1
        elif accuracy > 0.8:
            return 1.0
        else:
            # Linear interpolation: 0.5 → 0.1, 0.8 → 1.0
            return 0.1 + (accuracy - 0.5) * (1.0 - 0.1) / (0.8 - 0.5)
