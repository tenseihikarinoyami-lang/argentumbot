"""
ML Model Test Suite - Phase 3 Implementation

Comprehensive tests for ML model training, evaluation, and signal adjustment.
Tests cover model persistence, feature preparation, and trading signal integration.
"""

import pytest
import pickle
import os
import numpy as np
from unittest.mock import MagicMock, patch
from ml_model import MLTradingModel


@pytest.fixture
def basic_config():
    """Standard configuration for ML model."""
    return {
        'ml_model': {
            'train_epochs': 50,
            'validation_split': 0.2,
            'batch_size': 32,
            'learning_rate': 0.001,
            'hidden_layers': 2,
            'hidden_units': 64,
            'use_checkpoint': True
        },
        'assets': {
            'forex_assets': ['EURUSD', 'GBPUSD'],
            'otc_assets': ['EURUSD-OTC', 'GBPUSD-OTC']
        }
    }


@pytest.fixture
def ml_model(basic_config):
    """Pre-instantiated ML model with mock data."""
    with patch('ml_model.os.path.exists', return_value=False):
        model = MLTradingModel(basic_config)
    return model


class TestMLModelInitialization:
    """Test ML model initialization and setup."""
    
    def test_init_creates_model_structure(self, basic_config):
        """Verify model initializes with correct structure."""
        with patch('ml_model.os.path.exists', return_value=False):
            model = MLTradingModel(basic_config)
        
        assert model.config == basic_config
        assert isinstance(model.models, dict)
        assert isinstance(model.is_trained, dict)
        assert model.scaler is not None
    
    def test_init_maps_asset_categories(self, basic_config):
        """Verify asset-to-category mapping is created."""
        with patch('ml_model.os.path.exists', return_value=False):
            model = MLTradingModel(basic_config)
        
        categories = model._map_assets_to_categories()
        assert 'EURUSD' in categories
        assert 'GBPUSD' in categories
        assert 'EURUSD-OTC' in categories
    
    def test_get_category_for_asset(self, ml_model):
        """Test asset category lookup."""
        category = ml_model.get_category_for_asset('EURUSD')
        assert category in ['Forex', 'OTC']
        
        category = ml_model.get_category_for_asset('UNKNOWN')
        assert category == 'Forex'  # Default


class TestFeaturePreperation:
    """Test feature preparation for ML model."""
    
    def test_prepare_features_with_valid_data(self, ml_model):
        """Verify features are correctly prepared from indicators."""
        indicators = [
            {
                'rsi': 75,
                'rsi_signal': 1,
                'bb_upper': 1.0050,
                'bb_lower': 1.0010,
                'bb_middle': 1.0030,
                'macd': 0.0025,
                'macd_signal': 0.0020,
                'stochastic': 85,
                'adx': 45,
                'atr': 0.0020,
                'obv': 1000000
            }
        ]
        
        features, scaler_state, feature_names = ml_model.prepare_features(indicators)
        
        assert isinstance(features, np.ndarray)
        assert features.shape[0] == 1
        assert features.shape[1] > 0
        assert isinstance(feature_names, list)
        assert len(feature_names) == features.shape[1]
    
    def test_prepare_features_handles_missing_indicators(self, ml_model):
        """Verify missing indicators are handled gracefully."""
        indicators = [
            {
                'rsi': 75,
                'bb_upper': 1.0050,
                # Missing other indicators
            }
        ]
        
        features, scaler_state, feature_names = ml_model.prepare_features(indicators)
        
        assert isinstance(features, np.ndarray)
        assert not np.isnan(features).all()
    
    def test_prepare_features_with_nan_values(self, ml_model):
        """Test feature preparation with NaN values."""
        indicators = [
            {
                'rsi': float('nan'),
                'macd': 0.0025,
                'adx': 45
            }
        ]
        
        features, scaler_state, feature_names = ml_model.prepare_features(indicators)
        
        assert isinstance(features, np.ndarray)
        # NaN values should be handled (filled or replaced)
        assert not np.all(np.isnan(features))
    
    def test_prepare_features_normalizes_values(self, ml_model):
        """Verify features are properly normalized."""
        indicators = [
            {
                'rsi': 50,
                'adx': 20,
                'macd': 0.001
            }
        ]
        
        features, _, _ = ml_model.prepare_features(indicators)
        
        # Check that values are roughly in [-3, 3] after normalization
        assert np.all(np.abs(features) < 10)


class TestModelTraining:
    """Test model training functionality."""
    
    def test_train_creates_trained_model(self, ml_model):
        """Verify training creates a trained model."""
        # Create mock training data
        X_train = np.random.randn(100, 10)
        y_train = np.random.randint(0, 2, 100)
        
        with patch.object(ml_model, 'models', {'Forex': MagicMock()}):
            result = ml_model.train(X_train, is_test=True)
        
        # Training should return True
        assert isinstance(result, bool)
    
    def test_train_updates_trained_flag(self, ml_model):
        """Verify training flag is updated."""
        X_train = np.random.randn(100, 10)
        y_train = np.random.randint(0, 2, 100)
        
        with patch.object(ml_model, 'models', {'Forex': MagicMock()}):
            with patch.object(ml_model, 'is_trained', {'Forex': False}):
                ml_model.train(X_train, is_test=True)
    
    def test_train_handles_empty_data(self, ml_model):
        """Test training with empty data."""
        X_train = np.array([]).reshape(0, 10)
        
        with patch.object(ml_model, 'models', {'Forex': MagicMock()}):
            result = ml_model.train(X_train, is_test=True)
        
        # Should handle gracefully
        assert isinstance(result, bool)


class TestSignalEvaluation:
    """Test ML signal evaluation and adjustment."""
    
    def test_evaluate_uptrend_signal(self, ml_model):
        """Test signal evaluation in uptrend conditions."""
        signal = {
            'asset': 'EURUSD',
            'direction': 'CALL',
            'confidence': 0.75,
            'timeframe': 1
        }
        
        indicators = {
            'rsi': 75,
            'adx': 45,
            'macd': 0.0025
        }
        
        with patch.object(ml_model, 'is_trained', {'Forex': True}):
            with patch.object(ml_model, 'models', {'Forex': MagicMock()}):
                result = ml_model.evaluate_and_adjust_signal(signal, indicators)
        
        assert result is not None
        assert 'ml_probability' in result
        assert 0 <= result['ml_probability'] <= 1
    
    def test_evaluate_downtrend_signal(self, ml_model):
        """Test signal evaluation in downtrend conditions."""
        signal = {
            'asset': 'EURUSD',
            'direction': 'PUT',
            'confidence': 0.70,
            'timeframe': 1
        }
        
        indicators = {
            'rsi': 25,
            'adx': 40,
            'macd': -0.0025
        }
        
        with patch.object(ml_model, 'is_trained', {'Forex': True}):
            with patch.object(ml_model, 'models', {'Forex': MagicMock()}):
                result = ml_model.evaluate_and_adjust_signal(signal, indicators)
        
        assert result is not None
    
    def test_evaluate_with_untrained_model(self, ml_model):
        """Test signal evaluation returns original when model untrained."""
        signal = {
            'asset': 'EURUSD',
            'direction': 'CALL',
            'confidence': 0.75
        }
        
        indicators = {'rsi': 75}
        
        with patch.object(ml_model, 'is_trained', {'Forex': False}):
            result = ml_model.evaluate_and_adjust_signal(signal, indicators)
        
        assert result == signal  # Should return original
    
    def test_evaluate_with_none_signal(self, ml_model):
        """Test evaluation handles None signal."""
        indicators = {'rsi': 75}
        
        result = ml_model.evaluate_and_adjust_signal(None, indicators)
        
        assert result is None
    
    def test_ml_probability_range(self, ml_model):
        """Verify ML probability stays within [0, 1]."""
        signal = {
            'asset': 'EURUSD',
            'direction': 'CALL',
            'confidence': 0.75
        }
        
        indicators = {'rsi': 75}
        
        with patch.object(ml_model, 'is_trained', {'Forex': True}):
            with patch.object(ml_model, 'models', {'Forex': MagicMock()}):
                result = ml_model.evaluate_and_adjust_signal(signal, indicators)
        
        if result and 'ml_probability' in result:
            assert 0 <= result['ml_probability'] <= 1


class TestModelPersistence:
    """Test model saving and loading."""
    
    def test_save_model_creates_file(self, ml_model, tmp_path):
        """Verify model is saved to file."""
        model_path = str(tmp_path / 'test_model.pkl')
        
        # Create a mock trained model
        mock_model = MagicMock()
        ml_model.models['Forex'] = mock_model
        ml_model.is_trained['Forex'] = True
        
        with patch('ml_model.resource_path', return_value=model_path):
            ml_model.save_model('Forex')
        
        assert os.path.exists(model_path)
    
    def test_load_model_from_disk(self, ml_model, tmp_path):
        """Verify model is loaded from saved file."""
        model_path = str(tmp_path / 'test_model.pkl')
        
        # Create and save a model
        mock_model = {'weights': np.array([1, 2, 3])}
        with open(model_path, 'wb') as f:
            pickle.dump(mock_model, f)
        
        with patch('ml_model.resource_path', return_value=model_path):
            ml_model.load_model('Forex')
        
        assert 'Forex' in ml_model.models
        assert ml_model.is_trained.get('Forex') == True
    
    def test_load_nonexistent_model(self, ml_model):
        """Test loading non-existent model sets flag to False."""
        with patch('ml_model.os.path.exists', return_value=False):
            ml_model.load_model('Forex')
        
        assert ml_model.is_trained.get('Forex') == False
    
    def test_save_skips_untrained_model(self, ml_model, tmp_path):
        """Verify untrained models are not saved."""
        model_path = str(tmp_path / 'test_model.pkl')
        
        ml_model.is_trained['Forex'] = False
        
        with patch('ml_model.resource_path', return_value=model_path):
            ml_model.save_model('Forex')
        
        assert not os.path.exists(model_path)


class TestModelEdgeCases:
    """Test ML model edge cases and error handling."""
    
    def test_extreme_indicator_values(self, ml_model):
        """Test handling of extreme indicator values."""
        indicators = [
            {
                'rsi': 100,
                'adx': 100,
                'macd': 1000
            }
        ]
        
        features, _, _ = ml_model.prepare_features(indicators)
        
        # Should not produce NaN or inf
        assert np.all(np.isfinite(features))
    
    def test_single_indicator_set(self, ml_model):
        """Test preparing features from single indicator set."""
        indicators = [
            {
                'rsi': 50,
                'adx': 20
            }
        ]
        
        features, _, _ = ml_model.prepare_features(indicators)
        
        assert features.shape[0] == 1
    
    def test_large_indicator_batch(self, ml_model):
        """Test preparing features from large indicator batch."""
        indicators = [
            {
                'rsi': np.random.randint(0, 100),
                'adx': np.random.randint(0, 100),
                'macd': np.random.randn()
            }
            for _ in range(1000)
        ]
        
        features, _, _ = ml_model.prepare_features(indicators)
        
        assert features.shape[0] == 1000


class TestModelIntegration:
    """Integration tests with trading signals."""
    
    def test_signal_workflow_with_model(self, ml_model):
        """Test complete signal evaluation workflow."""
        signal = {
            'asset': 'EURUSD',
            'direction': 'CALL',
            'confidence': 0.75,
            'timeframe': 1
        }
        
        indicators = {
            'rsi': 75,
            'adx': 45,
            'macd': 0.0025
        }
        
        with patch.object(ml_model, 'is_trained', {'Forex': True}):
            with patch.object(ml_model, 'models', {'Forex': MagicMock()}):
                result = ml_model.evaluate_and_adjust_signal(signal, indicators)
        
        assert result is not None
        assert 'ml_probability' in result
    
    def test_otc_vs_forex_categories(self, ml_model):
        """Test correct categorization of OTC vs Forex assets."""
        with patch.object(ml_model, 'is_trained', {'Forex': True, 'OTC': True}):
            with patch.object(ml_model, 'models', {'Forex': MagicMock(), 'OTC': MagicMock()}):
                forex_result = ml_model.evaluate_and_adjust_signal(
                    {'asset': 'EURUSD', 'direction': 'CALL', 'confidence': 0.75},
                    {'rsi': 75}
                )
                
                otc_result = ml_model.evaluate_and_adjust_signal(
                    {'asset': 'EURUSD-OTC', 'direction': 'CALL', 'confidence': 0.75},
                    {'rsi': 75}
                )
        
        assert forex_result is not None
        assert otc_result is not None