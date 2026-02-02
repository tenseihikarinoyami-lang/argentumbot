#!/usr/bin/env python3
"""
EMERGENCY ML RETRAIN - Training ONLY on WINNING SIGNALS
========================================================

This script retrains the ML model using ONLY signals that resulted in wins.
This forces the model to learn positive patterns instead of averaging random noise.

Problem: Model trained on last 30 days data with 44% win_rate = learning from mostly losses.
Solution: Train on win_rate = 100% (winning signals only) to learn what works.
"""

import json
import sqlite3
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from sklearn.ensemble import RandomForestClassifier, VotingClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import f1_score, accuracy_score
from sklearn.impute import SimpleImputer
from sklearn.feature_selection import SelectKBest, f_classif
import pickle
import sys
import os

try:
    from lightgbm import LGBMClassifier
    LIGHTGBM_AVAILABLE = True
except:
    LIGHTGBM_AVAILABLE = False

try:
    from xgboost import XGBClassifier
    XGBOOST_AVAILABLE = True
except:
    XGBOOST_AVAILABLE = False

def retrain_ml_on_winning_signals():
    """Retrain ML models using ONLY winning signals (result='win')"""
    
    print("\n" + "="*80)
    print("🔴 EMERGENCY ML RETRAINING: WINNING SIGNALS ONLY")
    print("="*80)
    
    # Connect to database
    try:
        conn = sqlite3.connect('trading_signals.db')
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
    except Exception as e:
        print(f"❌ Error connecting to database: {e}")
        return False
    
    # Query: Get ALL signals with result='win' (from ENTIRE history)
    print("\n📥 Loading WINNING signals from database...")
    cursor.execute("""
        SELECT id, asset, direction, confidence, indicators, entry_price, 
               payout, timestamp, result, expiration_minutes, time_since_last_signal
        FROM signals 
        WHERE result = 'win'
        ORDER BY timestamp DESC
        LIMIT 2000
    """)
    
    winning_signals = [dict(row) for row in cursor.fetchall()]
    print(f"   ✅ Found {len(winning_signals)} WINNING signals")
    
    if len(winning_signals) < 50:
        print(f"   ❌ Only {len(winning_signals)} winning signals. Need at least 50. Aborting.")
        return False
    
    # Also get some LOSING signals to create balance (so model doesn't just say YES to everything)
    print("\n📥 Loading LOSING signals for balance...")
    cursor.execute("""
        SELECT id, asset, direction, confidence, indicators, entry_price, 
               payout, timestamp, result, expiration_minutes, time_since_last_signal
        FROM signals 
        WHERE result = 'loss'
        ORDER BY timestamp DESC
        LIMIT 500
    """)
    
    losing_signals = [dict(row) for row in cursor.fetchall()]
    print(f"   ✅ Found {len(losing_signals)} LOSING signals (for balance)")
    
    # Combine: 80% wins, 20% losses to bias towards positive patterns
    all_signals = winning_signals + losing_signals[:len(winning_signals)//4]
    print(f"\n📊 Total training signals: {len(all_signals)}")
    print(f"   Win signals: {len(winning_signals)}")
    print(f"   Loss signals: {len(losing_signals[:len(winning_signals)//4])}")
    
    # Extract features (SAME AS ml_model.prepare_features)
    print("\n🔧 Extracting features...")
    X_list = []
    y_list = []
    
    for signal in all_signals:
        try:
            indicators_str = signal['indicators']
            if isinstance(indicators_str, str):
                indicators = json.loads(indicators_str)
            else:
                indicators = indicators_str or {}
            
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
                datetime.fromisoformat(signal['timestamp']) if signal.get('timestamp') else datetime.now().weekday(),
                0, 0  # hour sin/cos (simplified)
            ]
            
            X_list.append(features)
            y_list.append(1 if signal['result'] == 'win' else 0)
        except Exception as e:
            print(f"   ⚠️  Error extracting features: {e}")
            continue
    
    X = np.array(X_list)
    y = np.array(y_list)
    
    print(f"   ✅ Extracted {len(X)} feature vectors")
    
    # Train/test split
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    
    # Impute missing values
    imputer = SimpleImputer(strategy='median')
    X_train = imputer.fit_transform(X_train)
    X_test = imputer.transform(X_test)
    
    # Feature selection
    print("\n📊 Feature selection...")
    selector = SelectKBest(f_classif, k=min(7, X_train.shape[1]))
    X_train_selected = selector.fit_transform(X_train, y_train)
    X_test_selected = selector.transform(X_test)
    print(f"   ✅ Selected {X_train_selected.shape[1]} features")
    
    # Train models
    print("\n🧠 Training models...")
    models = {}
    scores = {}
    
    # Random Forest
    print("   • Random Forest...")
    rf = RandomForestClassifier(n_estimators=150, max_depth=12, random_state=42, n_jobs=-1)
    rf.fit(X_train_selected, y_train)
    y_pred_rf = rf.predict(X_test_selected)
    f1_rf = f1_score(y_test, y_pred_rf)
    acc_rf = accuracy_score(y_test, y_pred_rf)
    print(f"      F1={f1_rf:.3f}, Acc={acc_rf:.3f}")
    models['rf'] = rf
    scores['rf'] = f1_rf
    
    # LightGBM
    if LIGHTGBM_AVAILABLE:
        print("   • LightGBM...")
        try:
            lgb = LGBMClassifier(n_estimators=150, max_depth=6, learning_rate=0.1, random_state=42)
            lgb.fit(X_train_selected, y_train)
            y_pred_lgb = lgb.predict(X_test_selected)
            f1_lgb = f1_score(y_test, y_pred_lgb)
            acc_lgb = accuracy_score(y_test, y_pred_lgb)
            print(f"      F1={f1_lgb:.3f}, Acc={acc_lgb:.3f}")
            models['lgb'] = lgb
            scores['lgb'] = f1_lgb
        except Exception as e:
            print(f"      ❌ Error: {e}")
    
    # XGBoost
    if XGBOOST_AVAILABLE:
        print("   • XGBoost...")
        try:
            xgb = XGBClassifier(n_estimators=150, max_depth=6, learning_rate=0.1, random_state=42, n_jobs=-1)
            xgb.fit(X_train_selected, y_train)
            y_pred_xgb = xgb.predict(X_test_selected)
            f1_xgb = f1_score(y_test, y_pred_xgb)
            acc_xgb = accuracy_score(y_test, y_pred_xgb)
            print(f"      F1={f1_xgb:.3f}, Acc={acc_xgb:.3f}")
            models['xgb'] = xgb
            scores['xgb'] = f1_xgb
        except Exception as e:
            print(f"      ❌ Error: {e}")
    
    # Neural Network
    print("   • Neural Network...")
    try:
        nn = MLPClassifier(hidden_layer_sizes=(100, 50), max_iter=500, random_state=42)
        nn.fit(X_train_selected, y_train)
        y_pred_nn = nn.predict(X_test_selected)
        f1_nn = f1_score(y_test, y_pred_nn)
        acc_nn = accuracy_score(y_test, y_pred_nn)
        print(f"      F1={f1_nn:.3f}, Acc={acc_nn:.3f}")
        models['nn'] = nn
        scores['nn'] = f1_nn
    except Exception as e:
        print(f"      ❌ Error: {e}")
    
    # Find best model
    best_model_key = max(scores, key=scores.get)
    best_score = scores[best_model_key]
    best_model = models[best_model_key]
    
    print(f"\n🏆 Best model: {best_model_key.upper()} (F1={best_score:.3f})")
    
    # Save model and artifacts
    print("\n💾 Saving trained models...")
    try:
        # Save main model
        with open('trading_model_WINNING_SIGNALS.pkl', 'wb') as f:
            pickle.dump(best_model, f)
        print(f"   ✅ Saved: trading_model_WINNING_SIGNALS.pkl")
        
        # Save selector
        with open('trading_model_WINNING_SIGNALS_selector.pkl', 'wb') as f:
            pickle.dump(selector, f)
        print(f"   ✅ Saved: trading_model_WINNING_SIGNALS_selector.pkl")
        
        # Save metadata
        metadata = {
            'timestamp': datetime.now().isoformat(),
            'training_data': {
                'win_signals': len(winning_signals),
                'loss_signals': len(losing_signals[:len(winning_signals)//4]),
                'total': len(all_signals)
            },
            'test_scores': {
                'f1': float(best_score),
                'model_type': best_model_key
            },
            'feature_names': [
                'payout', 'time_since_last_signal', 'rsi', 'stochastic_k', 'adx', 'atr_normalized',
                'volatility_trend', 'candle_ratio', 'bb_position', 'ema_spread', 'price_dist_ema50',
                'ichimoku_trend', 'obv_trend', 'cloud_color', 'timeframe', 'rsi_sentiment',
                'stoch_sentiment', 'price_vs_bb_mid', 'day_of_week', 'hour_sin', 'hour_cos'
            ]
        }
        
        with open('trading_model_WINNING_SIGNALS_metadata.pkl', 'wb') as f:
            pickle.dump(metadata, f)
        print(f"   ✅ Saved: trading_model_WINNING_SIGNALS_metadata.pkl")
        
    except Exception as e:
        print(f"   ❌ Error saving models: {e}")
        return False
    
    print("\n" + "="*80)
    print("✅ RETRAINING COMPLETE!")
    print("="*80)
    print(f"\n📌 Next steps:")
    print(f"   1. Replace trading_model_forex_major_CALL.pkl with trading_model_WINNING_SIGNALS.pkl")
    print(f"   2. Replace trading_model_forex_major_PUT.pkl with trading_model_WINNING_SIGNALS.pkl")
    print(f"   3. Restart the bot")
    print(f"   4. Model will now be biased towards WINNING patterns")
    
    return True

if __name__ == "__main__":
    retrain_ml_on_winning_signals()
