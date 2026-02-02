"""
Adaptive ML Model Wrapper - Integrates continuous learning into the existing ML model.

This module wraps the existing MLTradingModel with additional capabilities:
- Continuous retraining triggers
- Dynamic threshold adjustment
- Model performance tracking
- Ensemble weighted voting based on historical accuracy
"""

import logging
from typing import Dict, Any, Optional, Tuple
from datetime import datetime
import numpy as np

from retraining_engine import ContinuousLearningEngine
from signals_filter import SignalFilter
from database_extensions import add_extensions_to_database

logger = logging.getLogger(__name__)


class AdaptiveMLModel:
    """
    Adaptive ML model wrapper that adds continuous learning capabilities
    to the existing MLTradingModel.
    """
    
    def __init__(self, ml_model, database, config: Dict[str, Any] = None):
        """
        Initialize adaptive ML model.
        
        Args:
            ml_model: Existing MLTradingModel instance
            database: TradingDatabase instance
            config: Configuration dictionary
        """
        self.ml_model = ml_model
        self.database = database
        self.config = config or {}
        
        # Add database extensions if not already present
        if not hasattr(database, 'get_asset_win_rate'):
            add_extensions_to_database(database)
        
        # Initialize learning components
        self.learning_engine = ContinuousLearningEngine(ml_model, database, config)
        self.signal_filter = SignalFilter(database, None, config)
        
        logger.info("[ADAPTIVE-ML] Adaptive ML model initialized")
    
    def check_and_retrain_if_needed(self, current_stats: Dict[str, Any]) -> bool:
        """
        Check if retraining is needed and execute if necessary.
        
        Args:
            current_stats: Current trading statistics
            
        Returns:
            True if retraining was executed, False otherwise
        """
        try:
            reason = self.learning_engine.check_retrain_trigger(current_stats)
            
            if reason:
                return self.learning_engine.retrain_models(reason)
            
            return False
        
        except Exception as e:
            logger.error(f"[ADAPTIVE-ML] Error checking retrain trigger: {e}")
            return False
    
    def evaluate_and_filter_signal(self, signal: Dict[str, Any], asset: str, 
                                    indicators: Dict[str, Any]) -> Tuple[float, bool, Dict[str, Any]]:
        """
        🎯 CRITICAL v2: NO FILTERING - Return all signals as-is
        ML model is for LEARNING, not FILTERING
        
        Args:
            signal: Signal dictionary
            asset: Asset symbol
            indicators: Technical indicators
            
        Returns:
            Tuple of (score, should_execute, details)
        """
        try:
            # Get signal score for tracking
            score = signal.get('confidence', 0.5)
            
            # 🎯 CRITICAL: Always execute - NO filtering
            should_execute = True
            
            details = {
                'signal_score': score,
                'filtering': 'DISABLED',
                'should_execute': True,
                'asset': asset,
                'timestamp': datetime.now().isoformat(),
            }
            
            logger.info(f"[ADAPTIVE-ML] NO FILTERING: Execute {asset} (score={score:.3f})")
            return score, should_execute, details
        
        except Exception as e:
            logger.error(f"[ADAPTIVE-ML] Error evaluating signal: {e}")
            # Fallback: always execute
            ml_prob = signal.get('ml_probability', 0.5)
            return ml_prob, ml_prob > 0.55, {
                'error': str(e),
                'fallback': True,
                'ml_probability': ml_prob,
            }
    
    def record_signal_processed(self) -> None:
        """Record that a signal was processed (for retraining triggers)."""
        self.learning_engine.record_signal_processed()
    
    def get_model_health(self) -> Dict[str, Any]:
        """
        Get comprehensive model health metrics.
        
        Returns:
            Dictionary with health indicators
        """
        try:
            return self.learning_engine.get_model_health_metrics()
        except Exception as e:
            logger.warning(f"[ADAPTIVE-ML] Error getting model health: {e}")
            return {
                'error': str(e),
                'model_version': self.learning_engine.model_version,
            }
    
    def get_model_history(self, limit: int = 10) -> list:
        """
        Get recent model history.
        
        Args:
            limit: Maximum entries to return
            
        Returns:
            List of model history entries
        """
        return self.learning_engine.get_model_history(limit)
    
    # Proxy methods to underlying ML model
    @property
    def is_trained(self) -> bool:
        """Check if underlying ML model is trained."""
        return self.ml_model.is_trained
    
    def evaluate_and_adjust_signal(self, signal: Dict[str, Any], indicators: Dict[str, Any]) -> Dict[str, Any]:
        """
        Proxy to underlying ML model's evaluation method.
        
        Args:
            signal: Signal dictionary
            indicators: Technical indicators
            
        Returns:
            Adjusted signal dictionary
        """
        return self.ml_model.evaluate_and_adjust_signal(signal, indicators)
    
    def train(self, database, initial_training: bool = False) -> bool:
        """
        Proxy to underlying ML model's training method.
        
        Args:
            database: TradingDatabase instance
            initial_training: Whether this is initial training
            
        Returns:
            True if training succeeded
        """
        return self.ml_model.train(database, initial_training)
    
    def copy_current_model(self):
        """Create a backup copy of current model for rollback."""
        if hasattr(self.ml_model, 'copy_current_model'):
            return self.ml_model.copy_current_model()
        return None
    
    def restore_model(self, backup):
        """Restore model from backup."""
        if hasattr(self.ml_model, 'restore_model'):
            self.ml_model.restore_model(backup)
    
    def get_cross_validation_score(self, X, y) -> float:
        """
        Get cross-validation score for datasets.
        
        Args:
            X: Feature matrix
            y: Labels
            
        Returns:
            CV score
        """
        if hasattr(self.ml_model, 'get_cross_validation_score'):
            return self.ml_model.get_cross_validation_score(X, y)
        return 0.5
    
    def train_with_config(self, X, y, config: Dict[str, Any]) -> None:
        """
        Train model with specific configuration.
        
        Args:
            X: Feature matrix
            y: Labels
            config: Training configuration dictionary
        """
        if hasattr(self.ml_model, 'train_with_config'):
            self.ml_model.train_with_config(X, y, config)
