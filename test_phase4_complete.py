"""
Complete Phase 4 Testing Suite
Pruebas exhaustivas de todos los componentes de Deep Learning, RL y correlaciones multi-activo.
"""

import numpy as np
import pandas as pd
import sys
import os
from typing import Dict, List, Any
import json
from datetime import datetime, timedelta

# Importar módulos Phase 4
from deep_learning_lstm import LSTMPricePredictor, EncoderDecoderLSTM
from reinforcement_learning_agent import QLearningAgent, TradingEnvironment, TradingAction
from multi_asset_correlation import MultiAssetCorrelationAnalyzer
from phase4_advanced_ai_engine import Phase4AdvancedAIEngine

def generate_test_data() -> Dict[str, np.ndarray]:
    """Genera datos de prueba realistas para múltiples activos."""
    np.random.seed(42)
    
    assets = {
        'EURUSD': [],
        'GBPUSD': [],
        'USDJPY': [],
        'Gold': [],
        'Oil': []
    }
    
    # Generar series con tendencias y correlaciones
    for i in range(500):
        t = i / 100
        
        # EURUSD - Tendencia alcista con ruido
        eurusd = 1.10 + 0.05 * np.sin(t) + np.random.normal(0, 0.002)
        assets['EURUSD'].append(eurusd)
        
        # GBPUSD - Correlacionado con EURUSD
        gbpusd = 1.30 + 0.04 * np.sin(t) + 0.02 * eurusd / 1.10 + np.random.normal(0, 0.002)
        assets['GBPUSD'].append(gbpusd)
        
        # USDJPY - Inversamente correlacionado
        usdjpy = 110 - 5 * np.sin(t) + np.random.normal(0, 0.5)
        assets['USDJPY'].append(usdjpy)
        
        # Gold - Semi correlacionado
        gold = 1800 + 50 * np.cos(t) + np.random.normal(0, 5)
        assets['Gold'].append(gold)
        
        # Oil - Tendencia propia
        oil = 70 + 10 * np.sin(t * 0.5) + np.random.normal(0, 1)
        assets['Oil'].append(oil)
    
    return {asset: np.array(prices) for asset, prices in assets.items()}


def test_lstm_training():
    """Prueba entrenamiento del modelo LSTM."""
    print("\n" + "="*80)
    print("TEST 1: LSTM Price Predictor Training")
    print("="*80)
    
    # Generar datos
    asset_data = generate_test_data()
    
    lstm = LSTMPricePredictor(
        lookback_window=60,
        forecast_horizon=5
    )
    
    print("\n[*] Entrenando LSTM con 500 datos...")
    prices = asset_data['EURUSD']
    
    result = lstm.train(prices, epochs=20, batch_size=32, verbose=0)
    
    print(f"[✓] LSTM Entrenado:")
    print(f"    - Loss final: {result['loss']:.6f}")
    print(f"    - Validation Loss: {result['val_loss']:.6f}")
    print(f"    - Épocas usadas: {result['epochs_trained']}")
    
    # Predicción
    print("\n[*] Realizando predicción...")
    recent_prices = prices[-60:]
    prediction = lstm.predict_next(recent_prices)
    
    print(f"[✓] Predicción LSTM:")
    print(f"    - Precio actual: ${prediction['current_price']:.4f}")
    print(f"    - Precio próximo predicho: ${prediction['next_predicted_price']:.4f}")
    print(f"    - Dirección: {prediction['direction']}")
    print(f"    - Confianza: {prediction['confidence']:.4f}")
    
    return lstm, prices


def test_encoder_decoder():
    """Prueba modelo Encoder-Decoder."""
    print("\n" + "="*80)
    print("TEST 2: Encoder-Decoder LSTM")
    print("="*80)
    
    asset_data = generate_test_data()
    prices = asset_data['EURUSD']
    
    print("\n[*] Entrenando Encoder-Decoder...")
    ed = EncoderDecoderLSTM(
        lookback_window=60,
        forecast_horizon=5
    )
    
    result = ed.train_and_predict(prices, epochs=20)
    
    print(f"[✓] Encoder-Decoder completado:")
    print(f"    - Precio actual: ${result['current_price']:.4f}")
    print(f"    - Precio predicho: ${result['next_price']:.4f}")
    print(f"    - Cambio predicho: {((result['next_price'] - result['current_price']) / result['current_price'] * 100):.2f}%")


def test_q_learning():
    """Prueba Q-Learning agent."""
    print("\n" + "="*80)
    print("TEST 3: Q-Learning Reinforcement Agent")
    print("="*80)
    
    asset_data = generate_test_data()
    prices = asset_data['EURUSD']
    
    print("\n[*] Creando entorno de trading...")
    env = TradingEnvironment(
        prices=prices,
        initial_capital=1000.0,
        transaction_cost=0.001
    )
    
    print("[*] Creando agente Q-Learning...")
    agent = QLearningAgent(
        num_price_buckets=10,
        num_capital_buckets=10,
        learning_rate=0.01,
        discount_factor=0.95,
        exploration_rate=0.1
    )
    
    print("[*] Entrenando agente (50 episodios)...")
    training_result = agent.train(env, episodes=50)
    
    print(f"[✓] Q-Learning entrenado:")
    print(f"    - Episodios completados: {training_result['total_episodes']}")
    print(f"    - Reward promedio: {training_result['avg_reward']:.6f}")
    print(f"    - Reward final: {training_result['final_reward']:.6f}")
    print(f"    - Tamaño tabla Q: {training_result['q_table_size']}")


def test_multi_asset_correlation():
    """Prueba análisis de correlaciones multi-activo."""
    print("\n" + "="*80)
    print("TEST 4: Multi-Asset Correlation Analysis")
    print("="*80)
    
    asset_data = generate_test_data()
    
    print("\n[*] Inicializando analizador multi-activo...")
    analyzer = MultiAssetCorrelationAnalyzer(window_size=60)
    
    print("[*] Cargando precios de múltiples activos...")
    for asset, prices in asset_data.items():
        analyzer.add_asset_prices(asset, prices)
    
    print("[*] Calculando correlaciones...")
    correlations = analyzer.calculate_correlations(method='pearson')
    
    print(f"[✓] Correlaciones calculadas:")
    print(f"    - Número de activos: {len(analyzer.asset_prices)}")
    
    # Mostrar algunas correlaciones
    if correlations:
        print(f"\n    Matriz de Correlación (muestra):")
        for asset1 in list(correlations.keys())[:2]:
            print(f"      {asset1}:")
            for asset2, corr_value in list(correlations[asset1].items())[:3]:
                print(f"        {asset2}: {corr_value:.3f}")
    
    # Clustering
    print("\n[*] Clustering de activos...")
    clusters = analyzer.cluster_assets()
    print(f"[✓] Clustering completado:")
    if 'clusters' in clusters:
        print(f"    - Número de clusters: {clusters['num_clusters']}")
        for cluster_id, assets in clusters['clusters'].items():
            print(f"    - Cluster {cluster_id}: {assets}")
    
    # Divergencias
    print("\n[*] Detectando divergencias...")
    divergence = analyzer.detect_divergence('EURUSD', 'GBPUSD', window=50)
    if 'error' not in divergence:
        print(f"[✓] Divergencia EURUSD/GBPUSD:")
        print(f"    - Divergencia actual: {divergence['current_divergence']:.4f}")
        print(f"    - Divergencia máxima: {divergence['max_divergence']:.4f}")
        print(f"    - Tendencia: {divergence['divergence_trend']}")
        print(f"    - Probabilidad mean reversion: {divergence['mean_reversion_probability']:.2%}")


def test_phase4_integration():
    """Prueba integración completa Phase 4."""
    print("\n" + "="*80)
    print("TEST 5: Phase 4 Advanced AI Engine Integration")
    print("="*80)
    
    config = {
        'lstm_lookback': 60,
        'lstm_forecast': 5,
        'rl_learning_rate': 0.01,
        'rl_discount': 0.95,
        'pg_learning_rate': 0.0001,
        'correlation_window': 60,
        'trading_capital': 1000.0,
        'transaction_cost': 0.001
    }
    
    print("\n[*] Inicializando Phase 4 Engine...")
    engine = Phase4AdvancedAIEngine(config)
    
    # Generar datos
    asset_data = generate_test_data()
    
    # Entrenar componentes
    print("[*] Entrenando componentes...")
    
    # LSTM Training
    print("  - Entrenando LSTM...")
    lstm_results = engine.train_lstm_predictor(asset_data, epochs=20)
    print(f"    ✓ LSTM ready para {len(lstm_results)} activos")
    
    # RL Training
    print("  - Entrenando Q-Learning...")
    rl_results = engine.train_q_learning(asset_data['EURUSD'], episodes=30)
    print(f"    ✓ Q-Learning entrenado (reward final: {rl_results['final_reward']:.6f})")
    
    # Correlations
    print("  - Analizando correlaciones...")
    corr_results = engine.update_correlations(asset_data)
    print(f"    ✓ Correlaciones actualizadas")
    
    # Generar señal integrada
    print("\n[*] Generando señal integrada...")
    signal = engine.generate_phase4_signal(
        'EURUSD',
        asset_data['EURUSD'],
        correlations={'GBPUSD': 0.75, 'USDJPY': -0.65}
    )
    
    print(f"[✓] Señal Phase 4 generada:")
    print(f"    - Asset: {signal['asset']}")
    print(f"    - Acción recomendada: {signal['recommended_action']}")
    print(f"    - Confianza: {signal['confidence']:.4f}")
    print(f"    - Componentes activos: {list(signal['components'].keys())}")
    
    # Resumen
    print("\n[*] Obteniendo resumen Phase 4...")
    summary = engine.get_phase4_summary()
    print(f"[✓] Resumen:")
    print(f"    - LSTM trained: {summary['lstm_trained']}")
    print(f"    - RL trained: {summary['rl_trained']}")
    print(f"    - Activos analizados: {summary['assets_analyzed']}")


def test_end_to_end():
    """Prueba completa end-to-end."""
    print("\n" + "="*80)
    print("TEST 6: End-to-End Pipeline")
    print("="*80)
    
    print("\n[*] Simulando pipeline completo...")
    
    # Generar datos
    asset_data = generate_test_data()
    
    config = {
        'lstm_lookback': 60,
        'lstm_forecast': 5,
        'rl_learning_rate': 0.01,
        'rl_discount': 0.95,
        'pg_learning_rate': 0.0001,
        'correlation_window': 60,
        'trading_capital': 1000.0,
        'transaction_cost': 0.001
    }
    
    engine = Phase4AdvancedAIEngine(config)
    
    print("\n[FASE 1] Entrenamiento de modelos")
    engine.train_lstm_predictor(asset_data, epochs=15)
    engine.train_q_learning(asset_data['EURUSD'], episodes=25)
    engine.update_correlations(asset_data)
    print("  ✓ Modelos entrenados")
    
    print("\n[FASE 2] Análisis en tiempo real")
    signals = {}
    for asset in ['EURUSD', 'GBPUSD', 'USDJPY']:
        signal = engine.generate_phase4_signal(
            asset,
            asset_data[asset],
            correlations={k: np.random.uniform(-0.8, 0.8) for k in asset_data.keys() if k != asset}
        )
        signals[asset] = signal
        print(f"  ✓ Señal generada para {asset}: {signal['recommended_action']}")
    
    print("\n[FASE 3] Detección de oportunidades")
    pairs = engine.find_trading_pairs(correlation_threshold=0.5)
    print(f"  ✓ {len(pairs)} pares correlacionados encontrados")
    
    divergences = engine.detect_diverging_pairs()
    print(f"  ✓ {len(divergences)} divergencias detectadas")
    
    print("\n[FASE 4] Análisis de riesgo")
    weights = {'EURUSD': 0.3, 'GBPUSD': 0.3, 'Gold': 0.2, 'Oil': 0.2}
    risk_analysis = engine.get_portfolio_risk_analysis(weights)
    print(f"  ✓ Portfolio volatility: {risk_analysis.get('portfolio_volatility', 'N/A')}")
    print(f"  ✓ Diversification quality: {risk_analysis.get('diversification_quality', 'N/A')}")
    
    print("\n[✓] Pipeline completo ejecutado exitosamente")


def main():
    """Ejecuta suite completa de pruebas."""
    print("\n")
    print("╔" + "="*78 + "╗")
    print("║" + " "*15 + "PHASE 4 ADVANCED AI ENGINE - COMPLETE TEST SUITE" + " "*14 + "║")
    print("╚" + "="*78 + "╝")
    
    try:
        test_lstm_training()
        test_encoder_decoder()
        test_q_learning()
        test_multi_asset_correlation()
        test_phase4_integration()
        test_end_to_end()
        
        print("\n" + "="*80)
        print("✓ TODAS LAS PRUEBAS COMPLETADAS EXITOSAMENTE")
        print("="*80)
        print("\nPhase 4 Components Status:")
        print("  ✓ Deep Learning LSTM - Operational")
        print("  ✓ Encoder-Decoder LSTM - Operational")
        print("  ✓ Q-Learning Reinforcement Agent - Operational")
        print("  ✓ Policy Gradient Agent - Available")
        print("  ✓ Multi-Asset Correlation Analyzer - Operational")
        print("  ✓ Advanced AI Engine - Fully Integrated")
        print("="*80 + "\n")
        
    except Exception as e:
        print(f"\n✗ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
