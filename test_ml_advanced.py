#!/usr/bin/env python3
"""
Advanced ML Testing Script
Tests the new multi-model ML system with LightGBM, Neural Networks, and Ensemble voting.
"""

import sys
import os
import json
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, Any

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from ml_model import MLTradingModel
from database import TradingDatabase

def test_ml_system():
    """Test the complete ML system with multiple models."""
    print("🧪 TESTING ADVANCED ML SYSTEM")
    print("=" * 60)

    # Load config
    with open('config.json', 'r') as f:
        config = json.load(f)

    # Initialize database
    db = TradingDatabase()

    # Initialize ML model
    ml_model = MLTradingModel(config)

    print("✅ ML Model initialized")
    print(f"   Available models: XGBoost={ml_model.use_xgboost}, LightGBM={ml_model.use_lightgbm}, Neural Network={ml_model.use_neural_network}")

    # Test training
    print("\n🔄 Testing training...")
    success = ml_model.train(db, initial_training=True)

    if success:
        print("✅ Training completed successfully")
    else:
        print("⚠️  Training failed or insufficient data")
        return False

    # Test model info
    print("\n📊 Model Information:")
    for category in ml_model.asset_categories.keys():
        info = ml_model.get_model_info(category)
        if info['is_trained']:
            print(f"   {category.upper()}: {info['best_model']} (F1: {info['performance'].get(info['best_model'], {}).get('f1_score', 'N/A'):.3f})")

    # Test prediction with mock signal
    print("\n🎯 Testing prediction...")
    mock_signal = {
        'asset': 'EUR/USD',
        'payout': 85,
        'time_since_last_signal': 250,
        'expiration_minutes': 5
    }

    mock_indicators = {
        'close_price': 1.0850,
        'rsi': {'value': 65},
        'stochastic': {'k': 75},
        'adx': {'value': 25},
        'atr': {'value': 0.0015, 'volatility_trend': 0.8},
        'candle_ratio': {'value': 1.2},
        'bollinger': {
            'price_position': 0.7,
            'middle': 1.0820
        },
        'ema': {
            'values': {
                'ema_9': 1.0845,
                'ema_50': 1.0810
            }
        },
        'ichimoku': {
            'trend': 'bullish',
            'cloud_color': 'green'
        },
        'obv': {'trend': 'bullish'}
    }

    result = ml_model.evaluate_and_adjust_signal(mock_signal, mock_indicators)

    if result and 'ml_probability' in result:
        print("✅ Prediction successful:")
        print(f"   ML Probability: {result['ml_probability']:.3f}")
        print(f"   Model Used: {result.get('ml_model_used', 'unknown')}")
    else:
        print("❌ Prediction failed")
        return False

    print("\n🎉 ALL TESTS PASSED - ADVANCED ML SYSTEM WORKING!")
    return True

if __name__ == "__main__":
    try:
        test_ml_system()
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
