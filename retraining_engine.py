"""
Continuous Learning Engine - Monitors performance and retrains ML models automatically.

This module implements a sophisticated retraining system that:
1. Monitors recent performance metrics
2. Detects market regime changes
3. Triggers retraining when needed
4. Validates new models before deployment
5. Maintains version history and rollback capability
"""

import logging
from typing import Dict, Any, Optional, List, Tuple
from datetime import datetime, timedelta
import numpy as np
from pathlib import Path

logger = logging.getLogger(__name__)


class ContinuousLearningEngine:
    """Manages continuous model retraining and performance monitoring."""
    
    # Retraining triggers
    RETRAIN_TRIGGERS = {
        'signals_processed': 100,      # Retrain every 100 signals
        'wr_drop_threshold': 0.50,     # Retrain if WR < 50%
        'wr_improvement_target': 0.70, # Target win rate for improvement
        'hours_between_retrain': 24,   # Daily retraining schedule
    }
    
    # Model validation thresholds
    VALIDATION_THRESHOLDS = {
        'min_acceptable_accuracy': 0.50,  # New model must be at least 50% accurate
        'max_accuracy_drop': 0.05,        # Allow 5% drop from previous model
        'cv_min_folds': 3,                # Minimum cross-validation folds
    }
    
    def __init__(self, ml_model=None, database=None, config: Dict[str, Any] = None):
        """
        Initialize continuous learning engine.
        
        Args:
            ml_model: MLTradingModel instance
            database: TradingDatabase instance
            config: Configuration dictionary
        """
        self.ml_model = ml_model
        self.database = database
        self.config = config or {}
        
        # State tracking
        self.signals_since_retrain = 0
        self.last_retrain_time = datetime.now()
        self.model_version = 1
        self.model_history: List[Dict[str, Any]] = []
        
        # Performance tracking
        self.last_known_accuracy = 0.5
        self.performance_history: List[Tuple[datetime, float]] = []
        
        # Market regime detection
        self.market_regime_change_detected = False
        self.last_regime = 'normal'
        
        logger.info("[LEARNING] Continuous learning engine initialized")
    
    def check_retrain_trigger(self, current_stats: Dict[str, Any]) -> Optional[str]:
        """
        Check if any retraining trigger is satisfied.
        
        Returns reason if retraining should happen, None otherwise.
        
        Args:
            current_stats: Current trading statistics
            
        Returns:
            Retraining reason or None
        """
        try:
            # Trigger 1: Signal count threshold
            if self.signals_since_retrain >= self.RETRAIN_TRIGGERS['signals_processed']:
                reason = f"{self.signals_since_retrain} signals processed"
                logger.info(f"[LEARNING] 🔄 Retrain trigger: {reason}")
                return reason
            
            # Trigger 2: Win rate dropped significantly
            recent_wr = self.database.get_recent_win_rate(last_n=50)
            if recent_wr is not None and recent_wr < self.RETRAIN_TRIGGERS['wr_drop_threshold']:
                reason = f"Win rate dropped to {recent_wr:.1%}"
                logger.info(f"[LEARNING] 🔄 Retrain trigger: {reason}")
                return reason
            
            # Trigger 3: Daily retrain schedule
            hours_since_retrain = (datetime.now() - self.last_retrain_time).total_seconds() / 3600
            if hours_since_retrain > self.RETRAIN_TRIGGERS['hours_between_retrain']:
                reason = f"Scheduled (last retrain {hours_since_retrain:.0f}h ago)"
                logger.info(f"[LEARNING] 🔄 Retrain trigger: {reason}")
                return reason
            
            # Trigger 4: Market regime change detection
            if self._detect_market_regime_change(current_stats):
                reason = "Market regime changed"
                logger.info(f"[LEARNING] 🔄 Retrain trigger: {reason}")
                return reason
            
            return None
        
        except Exception as e:
            logger.warning(f"[LEARNING] Error checking retrain trigger: {e}")
            return None
    
    def retrain_models(self, reason: str, force: bool = False) -> bool:
        """
        Retrain ML models with latest data.
        
        Steps:
        1. Load latest trading data
        2. Train new models
        3. Validate new models
        4. Swap if valid, otherwise rollback
        
        Args:
            reason: Reason for retraining (for logging)
            force: Force retraining even if validation fails
            
        Returns:
            True if retraining succeeded, False otherwise
        """
        try:
            logger.info(f"[LEARNING] 🔄 Starting model retraining ({reason})...")
            
            # Step 1: Load and prepare data
            historical_trades = self._get_training_data()
            
            if len(historical_trades) < 50:
                logger.warning(f"[LEARNING] Not enough data to retrain ({len(historical_trades)} trades < 50 minimum)")
                return False
            
            logger.info(f"[LEARNING] Loaded {len(historical_trades)} trades for retraining")
            
            # Step 2: Feature engineering and dataset creation
            X, y = self._build_training_dataset(historical_trades)
            
            if X is None or len(X) < 50:
                logger.error("[LEARNING] Failed to build training dataset")
                return False
            
            logger.info(f"[LEARNING] Training dataset ready: {X.shape[0]} samples, {X.shape[1]} features")
            
            # Step 3: Train new model
            old_model = self.ml_model.copy_current_model()
            old_accuracy = self.last_known_accuracy
            
            try:
                # Configure training for continuous learning
                training_config = {
                    'regularization': 'aggressive',
                    'feature_selection': True,
                    'cross_validate': True,
                    'cv_folds': self.VALIDATION_THRESHOLDS['cv_min_folds'],
                }
                
                logger.info("[LEARNING] Training new model ensemble...")
                self.ml_model.train_with_config(X, y, training_config)
                
                new_accuracy = self.ml_model.get_cross_validation_score(X, y)
                logger.info(f"[LEARNING] New model accuracy: {new_accuracy:.2%}")
                
            except Exception as e:
                logger.error(f"[LEARNING] Error during training: {e}")
                self.ml_model.restore_model(old_model)
                return False
            
            # Step 4: Validate new model
            is_valid, validation_msg = self._validate_new_model(new_accuracy, old_accuracy)
            logger.info(f"[LEARNING] Validation: {validation_msg}")
            
            if is_valid or force:
                # New model is acceptable
                self.model_version += 1
                self._record_model_history(self.model_version, new_accuracy, reason)
                
                logger.info(f"[LEARNING] ✅ Model updated to v{self.model_version} (accuracy: {new_accuracy:.2%})")
                
                self.last_known_accuracy = new_accuracy
                self.last_retrain_time = datetime.now()
                self.signals_since_retrain = 0
                
                return True
            
            else:
                # New model is worse - rollback
                logger.warning(f"[LEARNING] ❌ New model rejected, rolling back")
                self.ml_model.restore_model(old_model)
                
                # Still update the timer to avoid constant retraining attempts
                self.last_retrain_time = datetime.now()
                
                return False
        
        except Exception as e:
            logger.error(f"[LEARNING] Unexpected error during retraining: {e}", exc_info=True)
            return False
    
    def _detect_market_regime_change(self, current_stats: Dict[str, Any]) -> bool:
        """
        Detect significant changes in market behavior.
        
        Changes detected:
        - Volatility shift (high/low)
        - Win rate trend reversal
        - Average trade duration change
        
        Args:
            current_stats: Current trading statistics
            
        Returns:
            True if regime change detected
        """
        try:
            if self.database is None:
                return False
            
            # Get last 100 trades
            recent_trades = self.database.get_recent_trades(100)
            if len(recent_trades) < 50:
                return False
            
            # Calculate current regime metrics
            current_win_rate = current_stats.get('win_rate', 0.5)
            current_volatility = self._calculate_volatility(recent_trades)
            current_avg_duration = np.mean([t.get('duration_seconds', 60) for t in recent_trades])
            
            # Compare with historical baseline
            historical_wr = self.database.get_recent_win_rate(last_n=200)
            
            # Regime change indicators
            wr_change = abs(current_win_rate - (historical_wr or 0.5))
            vol_change = current_volatility  # TODO: Compare with baseline
            
            if wr_change > 0.15:  # 15% WR shift indicates regime change
                logger.debug(f"[LEARNING] Regime change detected: WR shift {wr_change:.1%}")
                self.market_regime_change_detected = True
                return True
            
            return False
        
        except Exception as e:
            logger.warning(f"[LEARNING] Error detecting regime change: {e}")
            return False
    
    def _get_training_data(self) -> List[Dict[str, Any]]:
        """
        Get historical trades for retraining.
        
        Returns most recent 500 trades or all if fewer available.
        
        Returns:
            List of trade dictionaries
        """
        try:
            if self.database is None:
                return []
            
            trades = self.database.get_recent_trades(500)
            return trades or []
        
        except Exception as e:
            logger.error(f"[LEARNING] Error getting training data: {e}")
            return []
    
    def _build_training_dataset(self, trades: List[Dict[str, Any]]) -> Tuple[Optional[np.ndarray], Optional[np.ndarray]]:
        """
        Build feature matrix and labels from trades.
        
        This should match the feature engineering in ml_model.py
        
        Args:
            trades: List of historical trades
            
        Returns:
            Tuple of (X, y) arrays or (None, None) if error
        """
        try:
            # TODO: Import feature engineering from ml_model
            # For now, placeholder that assumes features are pre-extracted in trades
            
            X_list = []
            y_list = []
            
            for trade in trades:
                features = trade.get('features')
                result = trade.get('result')  # 'win' or 'loss'
                
                if features is None or result is None:
                    continue
                
                X_list.append(features)
                y_list.append(1 if result == 'win' else 0)
            
            if not X_list:
                logger.warning("[LEARNING] No valid training samples found")
                return None, None
            
            X = np.array(X_list, dtype=np.float32)
            y = np.array(y_list, dtype=np.int32)
            
            return X, y
        
        except Exception as e:
            logger.error(f"[LEARNING] Error building training dataset: {e}")
            return None, None
    
    def _validate_new_model(self, new_accuracy: float, old_accuracy: float) -> Tuple[bool, str]:
        """
        Validate if new model is suitable for deployment.
        
        Args:
            new_accuracy: New model's cross-validation score
            old_accuracy: Previous model's accuracy
            
        Returns:
            Tuple of (is_valid, message)
        """
        try:
            # Check 1: Minimum acceptable accuracy
            if new_accuracy < self.VALIDATION_THRESHOLDS['min_acceptable_accuracy']:
                msg = f"Accuracy too low ({new_accuracy:.2%} < {self.VALIDATION_THRESHOLDS['min_acceptable_accuracy']:.2%})"
                return False, msg
            
            # Check 2: Not significantly worse than previous model
            accuracy_drop = old_accuracy - new_accuracy
            max_drop = self.VALIDATION_THRESHOLDS['max_accuracy_drop']
            
            if accuracy_drop > max_drop:
                msg = f"Accuracy dropped too much ({accuracy_drop:.2%} > {max_drop:.2%})"
                return False, msg
            
            # Validation passed
            improvement = new_accuracy - old_accuracy
            if improvement > 0:
                msg = f"Model improved by {improvement:.2%}"
            else:
                msg = f"Model stable (slight decrease of {-improvement:.2%})"
            
            return True, msg
        
        except Exception as e:
            logger.warning(f"[LEARNING] Error validating model: {e}")
            return False, f"Validation error: {str(e)}"
    
    def _calculate_volatility(self, trades: List[Dict[str, Any]]) -> float:
        """
        Calculate portfolio volatility from recent trades.
        
        Args:
            trades: List of trades
            
        Returns:
            Volatility metric (standard deviation of returns)
        """
        try:
            if not trades:
                return 1.0
            
            returns = [t.get('profit', 0) / max(t.get('amount', 1), 1) for t in trades]
            volatility = np.std(returns) if len(returns) > 1 else 1.0
            
            return float(volatility)
        
        except Exception as e:
            logger.warning(f"[LEARNING] Error calculating volatility: {e}")
            return 1.0
    
    def _record_model_history(self, version: int, accuracy: float, reason: str) -> None:
        """
        Record model version in history for tracking and rollback.
        
        Args:
            version: Model version number
            accuracy: Model accuracy
            reason: Reason for retraining
        """
        try:
            entry = {
                'version': version,
                'timestamp': datetime.now().isoformat(),
                'accuracy': accuracy,
                'reason': reason,
                'signals_processed': self.signals_since_retrain,
            }
            
            self.model_history.append(entry)
            self.performance_history.append((datetime.now(), accuracy))
            
            logger.info(f"[LEARNING] Model v{version} recorded in history")
        
        except Exception as e:
            logger.warning(f"[LEARNING] Error recording model history: {e}")
    
    def record_signal_processed(self) -> None:
        """Record that a signal was processed (for trigger counting)."""
        self.signals_since_retrain += 1
    
    def get_model_health_metrics(self) -> Dict[str, Any]:
        """
        Get comprehensive model health metrics.
        
        Returns:
            Dictionary with health indicators
        """
        try:
            metrics = {
                'model_version': self.model_version,
                'last_retrain': self.last_retrain_time.isoformat(),
                'signals_since_retrain': self.signals_since_retrain,
                'current_accuracy': self.last_known_accuracy,
                'hours_since_retrain': (datetime.now() - self.last_retrain_time).total_seconds() / 3600,
                'model_history_count': len(self.model_history),
            }
            
            # Calculate accuracy trend
            if len(self.performance_history) >= 2:
                recent_acc = self.performance_history[-1][1]
                previous_acc = self.performance_history[-2][1]
                metrics['accuracy_trend'] = recent_acc - previous_acc
            
            return metrics
        
        except Exception as e:
            logger.warning(f"[LEARNING] Error getting health metrics: {e}")
            return {
                'model_version': self.model_version,
                'current_accuracy': self.last_known_accuracy,
            }
    
    def get_model_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get recent model history entries.
        
        Args:
            limit: Maximum number of entries to return
            
        Returns:
            List of model history entries
        """
        return self.model_history[-limit:] if self.model_history else []
