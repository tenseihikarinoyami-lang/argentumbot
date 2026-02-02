"""
ML Trading Model Module
Implements machine learning model for trading signal prediction.

Type Hints: Phase 3 Implementation
- All methods have complete type annotations
- Proper handling of pandas DataFrames and numpy arrays
- Dict returns properly typed with Optional values
"""

import numpy as np
import pandas as pd
from typing import Dict, Any, List, Tuple, Optional
from sklearn.ensemble import RandomForestClassifier, VotingClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split, cross_val_score, TimeSeriesSplit, GridSearchCV, RandomizedSearchCV
from sklearn.metrics import accuracy_score, f1_score, confusion_matrix, precision_score, recall_score, roc_auc_score
from sklearn.inspection import permutation_importance
from sklearn.feature_selection import SelectKBest, f_classif
try:
    from imblearn.over_sampling import SMOTE
    SMOTE_AVAILABLE = True
except ImportError:
    SMOTE_AVAILABLE = False
    print("SMOTE no disponible. Instala con: pip install imbalanced-learn")
try:
    from xgboost import XGBClassifier
    XGBOOST_AVAILABLE = True
except ImportError:
    XGBOOST_AVAILABLE = False
    print("XGBoost no disponible. Instala con: pip install xgboost")

try:
    from lightgbm import LGBMClassifier
    LIGHTGBM_AVAILABLE = True
except ImportError:
    LIGHTGBM_AVAILABLE = False
    print("LightGBM no disponible. Instala con: pip install lightgbm")

import json
import pickle
import sys
import os
from datetime import datetime, timedelta
from logger_config import setup_logger

logger = setup_logger(__name__)

def resource_path(relative_path: str) -> str:
    """
    Get absolute resource path for both development and PyInstaller environments.
    
    Args:
        relative_path: Relative path to resource
    
    Returns:
        Absolute path to resource
    """
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

class CrossValidationMetrics:
    """Phase 2: Cross-validation metrics container"""
    def __init__(self, model_name, category):
        self.model_name = model_name
        self.category = category
        self.fold_metrics = []
    
    def add_fold(self, fold_idx, metrics):
        self.fold_metrics.append({'fold': fold_idx, **metrics})
    
    def get_average_metrics(self):
        if not self.fold_metrics: return {}
        df = pd.DataFrame(self.fold_metrics)
        result = {}
        for col in df.columns:
            if col != 'fold':
                vals = [v for v in df[col] if v is not None]
                if vals:
                    result[f'{col}_mean'] = float(np.mean(vals))
                    result[f'{col}_std'] = float(np.std(vals))
        return result
    
    def get_stability_score(self):
        if len(self.fold_metrics) < 2: return 0.0
        f1s = [m.get('f1_score', 0) for m in self.fold_metrics]
        return float(max(0.0, 1.0 - min(np.std(f1s), 1.0)))
    
    def get_fold_details(self):
        return pd.DataFrame(self.fold_metrics)


class TimeSeriesCrossValidator:
    """Phase 2: Temporal cross-validator"""
    def __init__(self, n_splits=5):
        self.tscv = TimeSeriesSplit(n_splits=n_splits)
    
    def validate_model(self, model, X, y, model_name='Model', category='General'):
        cv = CrossValidationMetrics(model_name, category)
        for fold, (train_idx, val_idx) in enumerate(self.tscv.split(X)):
            X_train, X_val = X[train_idx], X[val_idx]
            y_train, y_val = y[train_idx], y[val_idx]
            imputer = SimpleImputer(strategy='median')
            X_train = imputer.fit_transform(X_train)
            X_val = imputer.transform(X_val)
            try:
                model.fit(X_train, y_train)
                y_pred = model.predict(X_val)
                y_pred_proba = model.predict_proba(X_val)[:, 1] if hasattr(model, 'predict_proba') else None
                metrics = self._calculate_metrics(y_val, y_pred, y_pred_proba)
                cv.add_fold(fold, metrics)
            except Exception as e:
                logger.warning(f'Fold {fold} error: {e}')
        return cv
    
    @staticmethod
    def _calculate_metrics(y_true, y_pred, y_pred_proba=None):
        metrics = {
            'accuracy': float(accuracy_score(y_true, y_pred)),
            'f1_score': float(f1_score(y_true, y_pred, average='weighted', zero_division=0)),
            'precision': float(precision_score(y_true, y_pred, average='weighted', zero_division=0)),
            'recall': float(recall_score(y_true, y_pred, average='weighted', zero_division=0))
        }
        cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
        if cm.size == 4:
            tn, fp, fn, tp = cm.ravel()
            metrics['specificity'] = float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0
        if y_pred_proba is not None and len(np.unique(y_true)) == 2:
            try:
                metrics['auc'] = float(roc_auc_score(y_true, y_pred_proba))
            except:
                metrics['auc'] = None
        return metrics

class FeatureImportanceAnalyzer:
    """Phase 4: Feature importance analysis for model interpretability"""
    def __init__(self, feature_names=None):
        self.feature_names = feature_names
        self.importance_scores = {}
        self.feature_rankings = {}
    
    def compute_importance(self, model, X, y, method='tree'):
        """
        Compute feature importance using specified method.
        
        Args:
            model: Trained sklearn model
            X: Feature matrix
            y: Target vector
            method: 'tree', 'permutation', or 'correlation'
        
        Returns:
            Dictionary with feature importances
        """
        if method == 'tree':
            if hasattr(model, 'feature_importances_'):
                importances = model.feature_importances_
            else:
                return {}
        elif method == 'permutation':
            try:
                result = permutation_importance(model, X, y, n_repeats=10, random_state=42, n_jobs=-1)
                importances = result.importances_mean
            except:
                return {}
        elif method == 'correlation':
            correlations = []
            for i in range(X.shape[1]):
                if X.shape[0] > 1:
                    corr = float(np.corrcoef(X[:, i], y)[0, 1])
                    correlations.append(abs(corr) if not np.isnan(corr) else 0.0)
                else:
                    correlations.append(0.0)
            importances = np.array(correlations)
        else:
            return {}
        
        if len(importances) > 0:
            self.importance_scores[method] = dict(zip(
                self.feature_names or [f'Feature_{i}' for i in range(len(importances))],
                importances
            ))
            return self.importance_scores[method]
        return {}
    
    def get_top_features(self, n=10, method='tree'):
        """Get top N most important features"""
        if method not in self.importance_scores:
            return {}
        
        sorted_features = sorted(
            self.importance_scores[method].items(),
            key=lambda x: abs(x[1]),
            reverse=True
        )
        return dict(sorted_features[:n])
    
    def get_importance_ranking(self):
        """Get feature ranking across all methods"""
        rankings = {}
        for method, scores in self.importance_scores.items():
            sorted_features = sorted(scores.items(), key=lambda x: abs(x[1]), reverse=True)
            rankings[method] = [f[0] for f in sorted_features]
        return rankings
    
    def get_stability_score(self):
        """Measure consistency of importance across methods"""
        if len(self.importance_scores) < 2:
            return 0.0
        
        all_features = set()
        for scores in self.importance_scores.values():
            all_features.update(scores.keys())
        
        top_5_sets = []
        for scores in self.importance_scores.values():
            sorted_features = sorted(scores.items(), key=lambda x: abs(x[1]), reverse=True)
            top_5 = set([f[0] for f in sorted_features[:5]])
            top_5_sets.append(top_5)
        
        if len(top_5_sets) < 2:
            return 0.0
        
        intersection = top_5_sets[0]
        for s in top_5_sets[1:]:
            intersection = intersection.intersection(s)
        
        return float(len(intersection) / 5.0) if len(top_5_sets) > 0 else 0.0

class EnsembleModelSelector:
    """Phase 4: Ensemble model combination optimization"""
    def __init__(self):
        self.ensemble_results = {}
        self.best_ensemble_config = {}
        self.weight_optimization_history = {}
    
    def evaluate_ensemble_combinations(self, models_dict, X, y):
        """
        Evaluate different ensemble voting strategies.
        
        Args:
            models_dict: Dictionary of {model_name: model_instance}
            X: Feature matrix
            y: Target vector
        
        Returns:
            Dictionary with ensemble evaluation results
        """
        results = {}
        
        if len(models_dict) < 2:
            logger.warning('Need at least 2 models for ensemble')
            return results
        
        try:
            tscv = TimeSeriesSplit(n_splits=3)
            ensemble_scores = {'soft': [], 'hard': []}
            
            for train_idx, val_idx in tscv.split(X):
                X_train, X_val = X[train_idx], X[val_idx]
                y_train, y_val = y[train_idx], y[val_idx]
                
                imputer = SimpleImputer(strategy='median')
                X_train = imputer.fit_transform(X_train)
                X_val = imputer.transform(X_val)
                
                for method in ['soft', 'hard']:
                    try:
                        estimators = [(name, model) for name, model in models_dict.items()]
                        voting = VotingClassifier(estimators=estimators, voting=method, n_jobs=-1)
                        voting.fit(X_train, y_train)
                        
                        y_pred = voting.predict(X_val)
                        f1 = f1_score(y_val, y_pred, average='weighted', zero_division=0)
                        ensemble_scores[method].append(f1)
                    except:
                        pass
            
            for method in ['soft', 'hard']:
                if ensemble_scores[method]:
                    results[method] = {
                        'mean_f1': float(np.mean(ensemble_scores[method])),
                        'std_f1': float(np.std(ensemble_scores[method]))
                    }
            
            self.ensemble_results = results
            return results
        except Exception as e:
            logger.warning(f'Ensemble evaluation failed: {e}')
            return results
    
    def optimize_ensemble_weights(self, best_models, X, y):
        """
        Optimize weights for ensemble voting.
        
        Args:
            best_models: Dictionary of {model_name: model_instance}
            X: Feature matrix
            y: Target vector
        
        Returns:
            Dictionary with optimized weights
        """
        if len(best_models) < 2:
            return {}
        
        try:
            tscv = TimeSeriesSplit(n_splits=3)
            best_weights = None
            best_score = -1
            
            weight_configs = [
                {name: 1.0 for name in best_models.keys()},
                {name: 2.0 if i == 0 else 1.0 for i, name in enumerate(best_models.keys())},
                {name: 3.0 if i < 2 else 1.0 for i, name in enumerate(best_models.keys())},
            ]
            
            for weights_config in weight_configs:
                cv_scores = []
                
                for train_idx, val_idx in tscv.split(X):
                    X_train, X_val = X[train_idx], X[val_idx]
                    y_train, y_val = y[train_idx], y[val_idx]
                    
                    imputer = SimpleImputer(strategy='median')
                    X_train = imputer.fit_transform(X_train)
                    X_val = imputer.transform(X_val)
                    
                    estimators = [(name, model) for name, model in best_models.items()]
                    voting = VotingClassifier(
                        estimators=estimators,
                        voting='soft',
                        weights=[weights_config.get(name, 1.0) for name, _ in estimators],
                        n_jobs=-1
                    )
                    voting.fit(X_train, y_train)
                    
                    y_pred = voting.predict(X_val)
                    f1 = f1_score(y_val, y_pred, average='weighted', zero_division=0)
                    cv_scores.append(f1)
                
                mean_score = float(np.mean(cv_scores))
                if mean_score > best_score:
                    best_score = mean_score
                    best_weights = weights_config
            
            self.weight_optimization_history['best_weights'] = best_weights
            self.weight_optimization_history['best_score'] = best_score
            return best_weights or {}
        except Exception as e:
            logger.warning(f'Weight optimization failed: {e}')
            return {}
    
    def get_best_ensemble_config(self):
        """Get best ensemble configuration"""
        return {
            'ensemble_results': self.ensemble_results,
            'optimized_weights': self.weight_optimization_history.get('best_weights', {}),
            'best_score': self.weight_optimization_history.get('best_score', 0.0)
        }
    
    def compare_ensemble_performance(self):
        """Compare different ensemble approaches"""
        return self.ensemble_results


class HyperparameterOptimizer:
    """Phase 3: Hyperparameter optimization using GridSearchCV with TimeSeriesSplit"""
    def __init__(self, n_splits=5, cv_strategy='grid', n_iter=20):
        self.n_splits = n_splits
        self.cv_strategy = cv_strategy
        self.n_iter = n_iter
        self.best_params = {}
        self.best_scores = {}
        self.search_results = {}
    
    def get_param_grids(self):
        param_grids = {
            'random_forest': {
                'n_estimators': [100, 200, 300],
                'max_depth': [8, 10, 12, 15],
                'min_samples_leaf': [5, 10, 15],
                'min_samples_split': [5, 10, 15],
                'max_features': ['sqrt', 'log2']
            },
            'xgboost': {
                'n_estimators': [100, 200, 300],
                'max_depth': [4, 5, 6, 7],
                'learning_rate': [0.01, 0.05, 0.1, 0.15],
                'subsample': [0.7, 0.8, 0.9],
                'colsample_bytree': [0.7, 0.8, 0.9],
                'gamma': [0, 1, 2]
            },
            'lightgbm': {
                'n_estimators': [100, 200, 300],
                'max_depth': [4, 5, 6, 7],
                'learning_rate': [0.01, 0.05, 0.1, 0.15],
                'num_leaves': [20, 30, 40],
                'subsample': [0.7, 0.8, 0.9],
                'colsample_bytree': [0.7, 0.8, 0.9]
            },
            'neural_network': {
                'hidden_layer_sizes': [(50,), (100,), (100, 50), (150, 75)],
                'alpha': [0.0001, 0.001, 0.01],
                'learning_rate_init': [0.001, 0.01, 0.1],
                'solver': ['adam', 'sgd']
            }
        }
        return param_grids
    
    def optimize(self, model, X, y, model_name, param_grid):
        tscv = TimeSeriesSplit(n_splits=self.n_splits)
        if self.cv_strategy == 'grid':
            search = GridSearchCV(
                model, param_grid, cv=tscv, scoring='f1_weighted',
                n_jobs=-1, verbose=0, error_score=0.0
            )
        else:
            search = RandomizedSearchCV(
                model, param_grid, cv=tscv, scoring='f1_weighted',
                n_iter=self.n_iter, n_jobs=-1, verbose=0, error_score=0.0, random_state=42
            )
        
        try:
            search.fit(X, y)
            self.best_params[model_name] = search.best_params_
            self.best_scores[model_name] = float(search.best_score_)
            self.search_results[model_name] = {
                'best_params': search.best_params_,
                'best_score': float(search.best_score_),
                'cv_results': search.cv_results_,
                'n_splits_used': self.n_splits
            }
            logger.info(f'Optimized {model_name}: score={search.best_score_:.4f}')
            return True
        except Exception as e:
            logger.warning(f'Optimization failed for {model_name}: {e}')
            return False
    
    def get_best_params(self, model_name):
        return self.best_params.get(model_name, {})
    
    def get_optimization_summary(self):
        summary = {}
        for model_name in self.best_scores:
            summary[model_name] = {
                'best_score': self.best_scores[model_name],
                'best_params': self.best_params[model_name]
            }
        return summary


class MLTradingModel:
    """
    Machine Learning Trading Model - Main orchestrator
    Handles ensemble of models: RandomForest, XGBoost, LightGBM, Neural Network
    """
    
    def __init__(self, config: Dict[str, Any]) -> None:
        """
        Initialize ML trading model with multiple algorithms and ensemble voting.

        Args:
            config: Configuration dictionary with ML settings
        """
        self.config = config
        # ✅ EXPERT TRADER CHANGE: Separate models for CALL and PUT
        self.models: Dict[str, Dict[str, Any]] = {}  # {'category': {'CALL': model, 'PUT': model}}
        self._is_trained_status: Dict[str, Dict[str, bool]] = {}
        self.best_models: Dict[str, Dict[str, str]] = {}
        self.model_performance: Dict[str, Dict[str, Any]] = {}
        self.feature_names: list[str] = []  # ✅ NEW: Store feature names for validation
        
        # ✅ FIX: Feature selection attributes for prediction
        self._feature_selector: Optional[Any] = None
        self._selected_feature_indices: Optional[np.ndarray] = None

        # Verificar disponibilidad de algoritmos avanzados
        self.use_xgboost = self.config.get('ml_settings', {}).get('use_xgboost', True) and XGBOOST_AVAILABLE
        self.use_lightgbm = self.config.get('ml_settings', {}).get('use_lightgbm', True) and LIGHTGBM_AVAILABLE
        self.use_neural_network = self.config.get('ml_settings', {}).get('use_neural_network', True)

        available_models = []
        if self.use_xgboost:
            available_models.append("XGBoost")
        if self.use_lightgbm:
            available_models.append("LightGBM")
        if self.use_neural_network:
            available_models.append("Neural Network")

        print(f"Modelos ML disponibles: {', '.join(available_models) if available_models else 'RandomForest (básico)'}")

        # Cargar categorías de activos
        try:
            with open(resource_path('asset_categories.json'), 'r') as f:
                self.asset_categories = json.load(f)
            self.asset_to_category = self._map_assets_to_categories()
        except Exception as e:
            logger.error(f"Error loading asset categories: {e}")
            self.asset_categories = {'general': list(range(1, 11))}
            self.asset_to_category = {}

        # Cargar todos los modelos existentes
        for category in list(self.asset_categories.keys()) + ['general']:
            self.load_model(category, 'CALL')
            self.load_model(category, 'PUT')

    @property
    def is_trained(self) -> bool:
        """Global status: True if at least one CALL and PUT model is trained for any category."""
        if not self._is_trained_status:
            return False
        for cat_dict in self._is_trained_status.values():
            if cat_dict.get('CALL', False) and cat_dict.get('PUT', False):
                return True
        return False

    def _map_assets_to_categories(self) -> Dict[str, str]:
        """Map asset names to their categories"""
        mapping = {}
        for category, assets in self.asset_categories.items():
            for asset in assets:
                mapping[str(asset)] = category
        return mapping

    def get_category_for_asset(self, asset: str) -> str:
        """Get category for a specific asset"""
        return self.asset_to_category.get(asset, 'general')

    def _get_model_configs(self) -> Dict[str, Dict[str, Any]]:
        """Get model configurations for training"""
        configs = {
            'random_forest': {
                'name': 'RandomForest',
                'model': RandomForestClassifier(n_estimators=100, max_depth=10, random_state=42, n_jobs=-1)
            }
        }
        
        if self.use_xgboost:
            configs['xgboost'] = {
                'name': 'XGBoost',
                'model': XGBClassifier(n_estimators=100, max_depth=5, learning_rate=0.1, random_state=42, n_jobs=-1)
            }
        
        if self.use_lightgbm:
            configs['lightgbm'] = {
                'name': 'LightGBM',
                'model': LGBMClassifier(
                    n_estimators=100, 
                    max_depth=5, 
                    learning_rate=0.1, 
                    random_state=42, 
                    n_jobs=-1,
                    verbose=-1,  # Suppress warning messages
                    min_data_in_leaf=5,  # Prevent overfitting on small groups
                    min_gain_to_split=0.0,  # Allow splits even with minimal gain
                    num_leaves=25,  # Control tree complexity
                    force_col_wise=True  # Force column-wise growth
                )
            }
        
        if self.use_neural_network:
            configs['neural_network'] = {
                'name': 'Neural Network',
                'model': MLPClassifier(hidden_layer_sizes=(100, 50), max_iter=500, random_state=42)
            }
        
        return configs

    def prepare_features(self, signals: List[Dict[str, Any]]) -> Tuple[np.ndarray, np.ndarray, List[str]]:
        """
        Prepare features from signals for training.
        
        Returns:
            Tuple of (X features, y targets, categories)
        """
        X_list = []
        y_list = []
        categories_list = []
        
        for signal in signals:
            try:
                # ✅ FIXED: Convert sqlite3.Row to dict if needed
                if hasattr(signal, 'keys'):  # sqlite3.Row has keys() method
                    signal = dict(signal)
                
                indicators = json.loads(signal['indicators']) if isinstance(signal['indicators'], str) else signal['indicators']
                
                # Extract 20 features (MUST MATCH evaluate_and_adjust_signal)
                entry_price = signal.get('entry_price', 1.0)
                
                features = [
                    signal.get('payout', 80),
                    signal.get('time_since_last_signal', 300),
                    indicators.get('rsi', {}).get('value', 50),
                    indicators.get('stochastic', {}).get('k', 50),
                    indicators.get('adx', {}).get('value', 20),
                    indicators.get('atr', {}).get('value', 0) / entry_price if entry_price else 0,
                    indicators.get('atr', {}).get('volatility_trend', 0),
                    indicators.get('candle_ratio', {}).get('value', 0),
                    indicators.get('bollinger', {}).get('price_position', 0.5),
                    (indicators.get('ema', {}).get('values', {}).get('ema_9', 0) - 
                     indicators.get('ema', {}).get('values', {}).get('ema_50', 0)),
                    (entry_price - indicators.get('ema', {}).get('values', {}).get('ema_50', 0)),
                    1 if indicators.get('ichimoku', {}).get('trend') == 'bullish' else (-1 if indicators.get('ichimoku', {}).get('trend') == 'bearish' else 0),
                    1 if indicators.get('obv', {}).get('trend') == 'bullish' else -1,
                    1 if indicators.get('ichimoku', {}).get('cloud_color') == 'green' else -1,
                    signal.get('expiration_minutes', 300),
                    1 if indicators.get('rsi', {}).get('value', 50) > 50 else -1,
                    1 if indicators.get('stochastic', {}).get('k', 50) > 50 else -1,
                    1 if entry_price > indicators.get('bollinger', {}).get('middle', 0) else -1,
                    # ✅ FIX: Use signal timestamp for temporal features to avoid data leakage
                    (datetime.fromisoformat(signal['timestamp']) if 'timestamp' in signal and signal['timestamp'] else datetime.now()).weekday(),
                    np.sin(2 * np.pi * (datetime.fromisoformat(signal['timestamp']) if 'timestamp' in signal and signal['timestamp'] else datetime.now()).hour / 24),
                    np.cos(2 * np.pi * (datetime.fromisoformat(signal['timestamp']) if 'timestamp' in signal and signal['timestamp'] else datetime.now()).hour / 24),
                ]
                
                X_list.append(features)
                y_list.append(1 if signal.get('result') == 'win' else 0)
                categories_list.append(self.get_category_for_asset(signal['asset']))
            except Exception as e:
                logger.warning(f"Error preparing features for signal: {e}")
                continue
        
        # ✅ NEW: Store feature names for validation
        self.feature_names = [
            'payout', 'time_since_last_signal', 'rsi', 'stochastic_k', 'adx', 'atr_normalized',
            'volatility_trend', 'candle_ratio', 'bb_position', 'ema_spread', 'price_dist_ema50',
            'ichimoku_trend', 'obv_trend', 'cloud_color', 'timeframe', 'rsi_sentiment',
            'stoch_sentiment', 'price_vs_bb_mid', 'day_of_week', 'hour_sin', 'hour_cos'
        ]
        
        return np.array(X_list), np.array(y_list), categories_list

    def _train_single_model(self, config: Dict[str, Any], X_train: np.ndarray, y_train: np.ndarray,
                           X_val: np.ndarray, y_val: np.ndarray) -> Tuple[Any, Dict[str, float]]:
        """Train single model and return metrics"""
        model = config['model']
        model.fit(X_train, y_train)
        
        y_pred = model.predict(X_val)
        y_pred_proba = model.predict_proba(X_val)[:, 1] if hasattr(model, 'predict_proba') else None
        
        metrics = {
            'accuracy': float(accuracy_score(y_val, y_pred)),
            'f1_score': float(f1_score(y_val, y_pred, average='weighted', zero_division=0)),
            'precision': float(precision_score(y_val, y_pred, average='weighted', zero_division=0)),
            'recall': float(recall_score(y_val, y_pred, average='weighted', zero_division=0)),
            'auc': float(roc_auc_score(y_val, y_pred_proba)) if y_pred_proba is not None and len(np.unique(y_val)) == 2 else None
        }
        
        return model, metrics

    def _create_ensemble(self, trained_models: Dict[str, Any]) -> VotingClassifier:
        """Create ensemble from trained models"""
        estimators = [(name, model) for name, model in trained_models.items()]
        ensemble = VotingClassifier(
            estimators=estimators, # type: ignore
            voting='soft',
            n_jobs=-1
        )
        return ensemble

    def _apply_feature_selection_and_smote(self, X_train: np.ndarray, y_train: np.ndarray, 
                                          X_val: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Apply Feature Selection (SelectKBest k=7) and SMOTE balancing.
        """
        n_features_original = X_train.shape[1]
        
        imputer = SimpleImputer(strategy='median')
        X_train = imputer.fit_transform(X_train)
        X_val = imputer.transform(X_val)
        logger.info(f"         🧹 NaN Imputation: Missing values replaced with median")
        
        k_features = min(7, n_features_original)
        selector = SelectKBest(f_classif, k=k_features)
        X_train_selected = selector.fit_transform(X_train, y_train)
        X_val_selected = selector.transform(X_val)
        
        selected_features_idx = selector.get_support(indices=True)
        logger.info(f"         📊 Feature Selection: {n_features_original} features → {k_features} features")
        logger.debug(f"         Selected feature indices: {selected_features_idx}")
        
        # ✅ FIX: Store the selector for use in predictions
        self._feature_selector = selector
        self._selected_feature_indices = selected_features_idx
        
        X_train_balanced = X_train_selected
        y_train_balanced = y_train
        
        if SMOTE_AVAILABLE:
            try:
                unique_classes = np.unique(y_train)
                if len(unique_classes) >= 2 and min(np.bincount(y_train)) >= 2:
                    smote = SMOTE(sampling_strategy=0.7, random_state=42, k_neighbors=3)
                    X_train_balanced, y_train_balanced = smote.fit_resample(X_train_selected, y_train)
                    logger.info(f"         ⚖️  SMOTE Balancing: Applied (new shape: {X_train_balanced.shape[0]} samples)")
            except Exception as e:
                logger.warning(f"         ⚠️  SMOTE Balancing failed: {e}. Continuing without balancing.")
        else:
            logger.warning(f"         ⚠️  SMOTE not available. Instala con: pip install imbalanced-learn")
        
        return X_train_balanced, X_val_selected, y_train_balanced

    def _validate_direction_with_indicators(self, direction: str, indicators: Dict[str, Any]) -> bool:
        """
        ✅ NEW: Validate that the direction makes sense with current indicators.
        This is a safeguard against incorrectly labeled CALL/PUT signals.
        
        Args:
            direction: 'CALL' or 'PUT'
            indicators: Dictionary of indicators
            
        Returns:
            True if direction is reasonable, False if it's likely wrong
        """
        rsi = indicators.get('rsi', {}).get('value', 50)
        ema_9 = indicators.get('ema', {}).get('values', {}).get('ema_9', 0)
        ema_50 = indicators.get('ema', {}).get('values', {}).get('ema_50', 0)
        price = indicators.get('close_price', 0)
        macd_hist = indicators.get('macd', {}).get('histogram', 0)
        
        # CALL (BUY) should make sense when:
        # - RSI is NOT extremely overbought (< 80)
        # - Price is above or near EMA20-50 (uptrend context)
        # - MACD is positive or at zero
        if direction == 'CALL':
            # Reject if RSI is extremely overbought (likely reversal DOWN)
            if rsi > 80:
                return False
            # Reject if price far below major EMAs (no uptrend support)
            if price < (ema_50 * 0.98) and ema_9 < ema_50:
                return False
            # Weak filter: prefer if price above EMA or MACD positive
            return True
        
        # PUT (SELL) should make sense when:
        # - RSI is NOT extremely oversold (> 20)
        # - Price is below or near EMA20-50 (downtrend context)
        # - MACD is negative or at zero
        elif direction == 'PUT':
            # Reject if RSI is extremely oversold (likely reversal UP)
            if rsi < 20:
                return False
            # Reject if price far above major EMAs (no downtrend support)
            if price > (ema_50 * 1.02) and ema_9 > ema_50:
                return False
            # Weak filter: prefer if price below EMA or MACD negative
            return True
        
        return True  # NEUTRAL or unknown direction

    def _validate_feature_shape(self, features: np.ndarray) -> bool:
        """
        ✅ NEW: Validate that features match expected size.
        
        Args:
            features: Feature array to validate
            
        Returns:
            True if valid, False otherwise
        """
        expected_size = len(self.feature_names) if self.feature_names else 20
        
        if features.shape[1] != expected_size:
            logger.warning(f"⚠️  Feature shape mismatch: got {features.shape[1]}, expected {expected_size}")
            logger.debug(f"Feature names expected: {self.feature_names}")
            return False
        return True

    def train(self, database: Any, initial_training: bool = False) -> bool:
        """
        Train multiple ML models and select the best one for each asset category.

        Args:
            database: Database instance with get_signals_by_date method
            initial_training: Whether this is initial training

        Returns:
            True if training succeeded, False otherwise
        """
        print("     [ML] Cargando senales de la base de datos para entrenamiento...")

        # Usar solo los últimos 30 días de datos para mantener el modelo relevante
        thirty_days_ago = datetime.now() - timedelta(days=30)
        signals = database.get_signals_by_date(start_date=thirty_days_ago)

        if len(signals) < 50:
            print(f"     [WARNING] Solo {len(signals)} senales en los ultimos 30 dias. Se necesitan al menos 50 para entrenar. Entrenamiento cancelado.")
            return False

        print(f"     [ML] Usando {len(signals)} senales de los ultimos 30 dias para el entrenamiento.")

        X_all, y_all, categories_all = self.prepare_features(signals)

        df = pd.DataFrame(X_all)
        df['target'] = y_all
        df['category'] = categories_all

        # ✅ EXPERT TRADER CHANGE: Add direction to the DataFrame for separate training
        df['direction'] = [s.get('direction', 'NEUTRAL') for s in signals]

        model_configs = self._get_model_configs()

        # Entrenar modelos para cada categoría
        for category in df['category'].unique():
            category_df = df[df['category'] == category]

            # ✅ EXPERT TRADER CHANGE: Train separate models for CALL and PUT
            for direction in ['CALL', 'PUT']:
                print(f"\n   --- Entrenando modelos para: {category.upper()} / {direction} ---")

                direction_df = category_df[category_df['direction'] == direction]

                if len(direction_df) < 30:
                    print(f"      ⚠️ Datos insuficientes ({len(direction_df)} señales) para entrenar modelo {direction} de {category}. Se necesitan al menos 30.")
                    continue

                X_cat = direction_df.drop(columns=['target', 'category', 'direction']).values
                y_cat = direction_df['target'].values

                if len(np.unique(y_cat)) < 2:
                    print(f"      ⚠️ No hay suficiente variedad de resultados (solo wins o losses) para entrenar el modelo {direction} de {category}.")
                    continue
                
                # Use the last 33% of data for validation in a time-series split
                tscv = TimeSeriesSplit(n_splits=3)
                for train_index, val_index in tscv.split(X_cat):
                    X_train, X_val = X_cat[train_index], X_cat[val_index]
                    y_train, y_val = y_cat[train_index], y_cat[val_index]
                
                # ✅ FIX: Apply SMOTE and Feature Selection to handle imbalanced classes and reduce noise
                X_train_processed, X_val_processed, y_train_processed = self._apply_feature_selection_and_smote(
                    X_train, y_train, X_val
                )

                # If processing failed or resulted in too few samples, skip
                if X_train_processed.shape[0] < 10:
                    print(f"      ⚠️ Datos insuficientes después del preprocesamiento para {category}/{direction}. Saltando.")
                    continue

                imputer = SimpleImputer(strategy='median')
                X_train = imputer.fit_transform(X_train)
                X_val = imputer.transform(X_val)

                trained_models = {}
                model_scores = {}

                for model_key, config in model_configs.items():
                    try:
                        print(f"      Entrenando {config['name']}...")
                        model, metrics = self._train_single_model(config, X_train_processed, y_train_processed, X_val_processed, y_val)
                        trained_models[model_key] = model
                        model_scores[model_key] = metrics
                        print(f"         {config['name']} - Accuracy: {metrics['accuracy']:.3f}, F1: {metrics['f1_score']:.3f}" +
                              (f", AUC: {metrics['auc']:.3f}" if metrics['auc'] else ""))
                    except Exception as e:
                        print(f"         ❌ Error entrenando {config['name']}: {e}")
                        continue

                if not trained_models:
                    print(f"      ❌ No se pudo entrenar ningún modelo para {category}/{direction}")
                    continue

                best_model_key = max(model_scores, key=lambda k: model_scores[k]['f1_score'])
                best_score = model_scores[best_model_key]['f1_score']
                print(f"      [BEST] Mejor modelo para {direction}: {model_configs[best_model_key]['name']} (F1: {best_score:.3f})")

                # Initialize category dicts if not present
                self.models.setdefault(category, {})
                self.best_models.setdefault(category, {})
                self.model_performance.setdefault(category, {})
                self._is_trained_status.setdefault(category, {})

                if len(trained_models) > 1:
                    try:
                        good_models = {k: v for k, v in trained_models.items() if model_scores[k]['f1_score'] > 0.5}
                        if len(good_models) > 1:
                            ensemble = self._create_ensemble(good_models)
                            ensemble.fit(X_train_processed, y_train_processed)
                            y_pred_ensemble = ensemble.predict(X_val_processed)
                            ensemble_f1 = f1_score(y_val, y_pred_ensemble, average='weighted')
                            print(f"      [ENSEMBLE] F1-Score: {ensemble_f1:.3f}")

                            if ensemble_f1 > best_score:
                                print("         Usando Ensemble (mejor rendimiento)")
                                self.models[category][direction] = ensemble
                                self.best_models[category][direction] = 'ensemble'
                            else:
                                self.models[category][direction] = trained_models[best_model_key]
                                self.best_models[category][direction] = best_model_key
                        else:
                            self.models[category][direction] = trained_models[best_model_key]
                            self.best_models[category][direction] = best_model_key
                    except Exception as e:
                        print(f"         ❌ Error creando ensemble: {e}")
                        self.models[category][direction] = trained_models[best_model_key]
                        self.best_models[category][direction] = best_model_key
                else:
                    self.models[category][direction] = trained_models[best_model_key]
                    self.best_models[category][direction] = best_model_key

                self.model_performance[category][direction] = model_scores
                self._is_trained_status[category][direction] = True
                # ✅ BUG FIX: Call save_model with both category and direction
                self.save_model(category, direction)

        return True

    def evaluate_and_adjust_signal(self, signal: Optional[Dict[str, Any]], indicators: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        ✅ EXPERT TRADER MODE: Evaluate signal with ML model + Price Action validation.
        Filters out counter-trend reversals and false breakouts.
        ✅ CRITICAL FIX: Uses separate CALL/PUT models to decide direction and probability.

        Args:
            signal: Signal dictionary (can be None)
            indicators: Indicator values dictionary

        Returns:
            Signal with added ml_probability and direction, or None
        """
        if signal is None:
            return None

        asset_category = self.get_category_for_asset(signal['asset'])

        # Check if both CALL and PUT models are trained for the category
        is_call_trained = self._is_trained_status.get(asset_category, {}).get('CALL', False)
        is_put_trained = self._is_trained_status.get(asset_category, {}).get('PUT', False)

        if not (is_call_trained and is_put_trained):
            if signal:
                signal['ml_probability'] = 0.50
                signal['ml_model_used'] = 'not_fully_trained'
            return signal

        try:
            # ✅ FIX: Use signal timestamp for temporal features
            timestamp_str = signal.get('timestamp')
            if timestamp_str and isinstance(timestamp_str, str):
                try:
                    signal_time = datetime.fromisoformat(timestamp_str)
                except (ValueError, TypeError):
                    signal_time = datetime.now()
            elif isinstance(timestamp_str, datetime):
                signal_time = timestamp_str
            else:
                signal_time = datetime.now()
            entry_price = indicators.get('close_price', 1.0)

            # Optimal expiration time logic (1-5 minutes)
            atr_value = indicators.get('atr', {}).get('value', 0.0001)
            atr_normalized = (atr_value / entry_price) * 10000  # Normalize ATR
            if atr_normalized > 1.5: # High volatility
                optimal_expiration = 1
            elif atr_normalized < 0.5: # Low volatility
                optimal_expiration = 5
            else: # Medium volatility
                optimal_expiration = 3
            
            signal['expiration_minutes'] = optimal_expiration

            features_raw = np.array([[
                signal.get('payout', 80),
                signal.get('time_since_last_signal', 300),
                indicators.get('rsi', {}).get('value', 50),
                indicators.get('stochastic', {}).get('k', 50),
                indicators.get('adx', {}).get('value', 20),
                indicators.get('atr', {}).get('value', 0) / entry_price if entry_price else 0,
                indicators.get('atr', {}).get('volatility_trend', 0),
                indicators.get('candle_ratio', {}).get('value', 0),
                indicators.get('bollinger', {}).get('price_position', 0.5),
                (indicators.get('ema', {}).get('values', {}).get('ema_9', 0) - 
                 indicators.get('ema', {}).get('values', {}).get('ema_50', 0)),
                (entry_price - indicators.get('ema', {}).get('values', {}).get('ema_50', 0)),
                1 if indicators.get('ichimoku', {}).get('trend') == 'bullish' else (-1 if indicators.get('ichimoku', {}).get('trend') == 'bearish' else 0),
                1 if indicators.get('obv', {}).get('trend') == 'bullish' else -1,
                1 if indicators.get('ichimoku', {}).get('cloud_color') == 'green' else -1,
                signal['expiration_minutes'],
                1 if indicators.get('rsi', {}).get('value', 50) > 50 else -1,
                1 if indicators.get('stochastic', {}).get('k', 50) > 50 else -1,
                1 if entry_price > indicators.get('bollinger', {}).get('middle', 0) else -1,
                signal_time.weekday(),
                np.sin(2 * np.pi * signal_time.hour / 24),
                np.cos(2 * np.pi * signal_time.hour / 24),
            ]])

            # ✅ FIX: Apply feature selection same as training
            features = features_raw
            if self._feature_selector is not None:
                try:
                    features = self._feature_selector.transform(features_raw)
                except Exception as e:
                    logger.warning(f"Feature selection failed in prediction: {e}. Using raw features.")

            features = np.nan_to_num(features, nan=0.0, posinf=0.0, neginf=0.0)

            # ✅ EXPERT TRADER CHANGE: Get probabilities from both models
            model_call = self.models[asset_category]['CALL']
            model_put = self.models[asset_category]['PUT']

            prob_call = model_call.predict_proba(features)[0]
            prob_put = model_put.predict_proba(features)[0]

            win_prob_call = prob_call[np.where(model_call.classes_ == 1)[0][0]]
            win_prob_put = prob_put[np.where(model_put.classes_ == 1)[0][0]]

            min_ml_prob = self.config.get('ml_settings', {}).get('min_ml_win_probability', 0.60) # Increased threshold

            # ✅ FIX: Robust decision logic
            prob_diff = abs(win_prob_call - win_prob_put)

            # 1. If the probability difference is small, the signal is ambiguous
            if prob_diff < 0.10:
                logger.info(f"     [ML-REJECT] Ambiguous signal. Prob diff < 10%. CALL={win_prob_call:.2f}, PUT={win_prob_put:.2f}")
                return None

            # 2. Choose the direction with higher probability, if it meets the minimum threshold
            if win_prob_call > win_prob_put and win_prob_call >= min_ml_prob:
                signal['direction'] = 'CALL'
                signal['ml_probability'] = float(win_prob_call)
                signal['ml_model_used'] = self.best_models[asset_category]['CALL']
                logger.info(f"     ✅ [ML-DECISION] CALL signal approved. Prob: {win_prob_call:.2f} > {win_prob_put:.2f} (PUT)")
            elif win_prob_put > win_prob_call and win_prob_put >= min_ml_prob:
                signal['direction'] = 'PUT'
                signal['ml_probability'] = float(win_prob_put)
                signal['ml_model_used'] = self.best_models[asset_category]['PUT']
                logger.info(f"     ✅ [ML-DECISION] PUT signal approved. Prob: {win_prob_put:.2f} > {win_prob_call:.2f} (CALL)")
            else:
                # 3. If neither meets the criteria, reject the signal
                logger.info(f"     ❌ [ML-REJECT] No clear winner above threshold. CALL={win_prob_call:.2f}, PUT={win_prob_put:.2f}, Threshold={min_ml_prob}")
                return None

        except Exception as e:
            logger.error(f"     ❌ Error en predicción ML: {e}")
            signal['ml_probability'] = 0.50
            signal['ml_model_used'] = 'error'
            return signal # Return original signal on error

        return signal

    def save_model(self, category: str, direction: str) -> None:
         """
         Save trained model and metadata to disk.

         Args:
             category: Asset category name
             direction: 'CALL' or 'PUT'
         """
         if not self.models.get(category, {}).get(direction) or not self._is_trained_status.get(category, {}).get(direction):
             return

         # ✅ FIX: Create models directory if it doesn't exist
         models_dir = 'models'
         os.makedirs(models_dir, exist_ok=True)
         
         model_path = os.path.join(models_dir, f'trading_model_{category}_{direction}.pkl')
         metadata_path = os.path.join(models_dir, f'trading_model_{category}_{direction}_metadata.pkl')
         selector_path = os.path.join(models_dir, f'trading_model_{category}_{direction}_selector.pkl')

         try:
             # Guardar modelo
             with open(model_path, 'wb') as f:
                 pickle.dump(self.models[category][direction], f)

             # ✅ FIX: Guardar feature selector si existe
             if self._feature_selector is not None:
                 with open(selector_path, 'wb') as f:
                     pickle.dump(self._feature_selector, f)

             # Guardar metadata
             metadata = {
                 'best_model': self.best_models.get(category, {}).get(direction, 'unknown'),
                 'performance': self.model_performance.get(category, {}).get(direction, {}),
                 'trained_at': datetime.now().isoformat(),
                 'is_trained': self._is_trained_status.get(category, {}).get(direction, False),
                 'feature_names': self.feature_names,
                 'has_selector': self._feature_selector is not None
             }

             with open(metadata_path, 'wb') as f:
                 pickle.dump(metadata, f)

             model_name = self.best_models.get(category, {}).get(direction, 'unknown')
             print(f"     [SAVED] Modelo '{model_name}' para '{category}/{direction}' guardado en {model_path}")

         except Exception as e:
             logger.error(f"Error guardando modelo para {category}/{direction}: {e}")

    def load_model(self, category: str, direction: str) -> None:
        """
        Load model and metadata from disk.

        Args:
            category: Asset category name
            direction: 'CALL' or 'PUT'
        """
        # ✅ FIX: Load from models directory
        models_dir = 'models'
        model_path = os.path.join(models_dir, f'trading_model_{category}_{direction}.pkl')
        metadata_path = os.path.join(models_dir, f'trading_model_{category}_{direction}_metadata.pkl')
        selector_path = os.path.join(models_dir, f'trading_model_{category}_{direction}_selector.pkl')

        # Initialize category dicts
        self.models.setdefault(category, {})
        self._is_trained_status.setdefault(category, {})
        self.best_models.setdefault(category, {})
        self.model_performance.setdefault(category, {})

        if os.path.exists(model_path):
            try:
                if not os.path.isfile(model_path):
                    logger.warning(f"Model path is not a file: {model_path}")
                    self._is_trained_status[category][direction] = False
                    return

                with open(model_path, 'rb') as f:
                    self.models[category][direction] = pickle.load(f)

                # ✅ FIX: Load feature selector if it exists
                if os.path.exists(selector_path):
                    try:
                        with open(selector_path, 'rb') as f:
                            self._feature_selector = pickle.load(f)
                            logger.debug(f"Feature selector loaded for {category}/{direction}")
                    except Exception as e:
                        logger.warning(f"Could not load feature selector: {e}")

                if os.path.exists(metadata_path):
                    with open(metadata_path, 'rb') as f:
                        metadata = pickle.load(f)
                        self.best_models[category][direction] = metadata.get('best_model', 'unknown')
                        self.model_performance[category][direction] = metadata.get('performance', {})
                        self._is_trained_status[category][direction] = metadata.get('is_trained', True)
                        if 'feature_names' in metadata and not self.feature_names:
                            self.feature_names = metadata['feature_names']
                    self._is_trained_status[category][direction] = True
                else:
                    self.best_models[category][direction] = 'legacy_model'
                    self._is_trained_status[category][direction] = True

                model_name = self.best_models.get(category, {}).get(direction, 'unknown')
                logger.info(f"     [ML] Modelo '{model_name}' para '{category}/{direction}' cargado desde disco.")
            except Exception as e:
                logger.error(f"     [ML] Error cargando modelo desde {model_path}: {e}")
                self._is_trained_status[category][direction] = False
                self.best_models[category][direction] = 'error'
        else:
            self._is_trained_status[category][direction] = False
            self.best_models[category][direction] = 'not_trained'

    def analyze_category_features(self, category: str, X: np.ndarray, y: np.ndarray, 

                                  feature_names: Optional[list[str]] = None) -> Dict[str, Any]:
        """
        Analyze feature importance for a category using multiple methods.
        """
        analyzer = FeatureImportanceAnalyzer(feature_names=feature_names)
        results = {}
        
        model_configs = self._get_model_configs()
        for model_key, config in model_configs.items():
            model = config['model']
            
            try:
                imputer = SimpleImputer(strategy='median')
                X_imputed = imputer.fit_transform(X)
                
                model.fit(X_imputed, y)
                
                if hasattr(model, 'feature_importances_'):
                    analyzer.compute_importance(model, X_imputed, y, method='tree')
                
                analyzer.compute_importance(model, X_imputed, y, method='permutation')
                analyzer.compute_importance(model, X_imputed, y, method='correlation')
                
            except Exception as e:
                logger.warning(f'Feature analysis failed for {config["name"]}: {e}')
        
        results = {
            'top_features_tree': analyzer.get_top_features(n=10, method='tree'),
            'top_features_permutation': analyzer.get_top_features(n=10, method='permutation'),
            'top_features_correlation': analyzer.get_top_features(n=10, method='correlation'),
            'feature_rankings': analyzer.get_importance_ranking(),
            'stability_score': analyzer.get_stability_score()
        }
        
        logger.info(f'Feature analysis completed for {category}')
        return results

    def select_best_ensemble(self, category: str, X: np.ndarray, y: np.ndarray) -> Dict[str, Any]:
        """
        Select best ensemble configuration for a category.
        """
        selector = EnsembleModelSelector()
        
        model_configs = self._get_model_configs()
        trained_models = {}
        
        try:
            imputer = SimpleImputer(strategy='median')
            X_imputed = imputer.fit_transform(X)
            
            for model_key, config in model_configs.items():
                model = config['model']
                try:
                    model.fit(X_imputed, y)
                    trained_models[config['name']] = model
                except:
                    continue
            
            if len(trained_models) < 2:
                logger.warning(f'Not enough trained models for ensemble in {category}')
                return {}
            
            ensemble_eval = selector.evaluate_ensemble_combinations(trained_models, X_imputed, y)
            
            if ensemble_eval:
                weights = selector.optimize_ensemble_weights(trained_models, X_imputed, y)
            else:
                weights = {}
            
            config = selector.get_best_ensemble_config()
            
            logger.info(f'Ensemble selection completed for {category}')
            return config
            
        except Exception as e:
            logger.warning(f'Ensemble selection failed for {category}: {e}')
            return {}

    def optimize_category_hyperparams(self, category: str, X: np.ndarray, y: np.ndarray, 
                                      cv_strategy: str = 'randomized') -> Dict[str, Any]:
        """
        ✅ FIXED: Moved out of select_best_ensemble method.
        Optimize hyperparameters for a category using TimeSeriesSplit.
        
        Args:
            category: Asset category
            X: Feature matrix
            y: Target vector
            cv_strategy: 'grid' or 'randomized' search
        
        Returns:
            Optimization results dictionary
        """
        optimizer = HyperparameterOptimizer(n_splits=5, cv_strategy=cv_strategy)
        param_grids = optimizer.get_param_grids()
        results = {}
        
        model_configs = self._get_model_configs()
        for model_key, config in model_configs.items():
            if model_key in param_grids:
                model = config['model']
                param_grid = param_grids[model_key]
                success = optimizer.optimize(model, X, y, config['name'], param_grid)
                if success:
                    results[config['name']] = {
                        'best_params': optimizer.get_best_params(config['name']),
                        'best_score': optimizer.best_scores.get(config['name'], 0.0)
                    }
        
        logger.info(f'Hyperparameter optimization completed for {category}')
        return results

    def get_model_info(self, category: str) -> Dict[str, Any]:
        """
        Get information about the model for a specific category.

        Args:
            category: Asset category name

        Returns:
            Dictionary with model information
        """
        is_trained_call = self._is_trained_status.get(category, {}).get('CALL', False)
        is_trained_put = self._is_trained_status.get(category, {}).get('PUT', False)
        return {
            'is_trained': self.is_trained,
            'best_model_call': self.best_models.get(category, {}).get('CALL', 'unknown'),
            'best_model_put': self.best_models.get(category, {}).get('PUT', 'unknown'),
            'performance_call': self.model_performance.get(category, {}).get('CALL', {}),
            'performance_put': self.model_performance.get(category, {}).get('PUT', {}),
            'available_models': ['random_forest', 'xgboost', 'lightgbm', 'neural_network']
        }
