"""
Testing Script para Advanced AI Engine
======================================

Valida que todos los componentes de la IA funcionen correctamente.

Uso: python test_advanced_ai.py
"""

import json
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import sys
from typing import Dict, Any

# Importar componentes
try:
    from advanced_ai_engine import (
        AdvancedAIEngine,
        PatternRecognizer,
        MarketSentimentAnalyzer,
        EnsemblePredictor,
        AdaptiveRiskManager,
        ConfidenceLevel,
        MarketPhase,
        StrategyType
    )
    from ai_integration_layer import (
        AISignalAdapter,
        AIEnhancedSignalGenerator
    )
    print("✓ Módulos importados exitosamente\n")
except ImportError as e:
    print(f"✗ Error importando módulos: {e}")
    sys.exit(1)


def generate_sample_dataframe(
    trend: str = 'neutral',
    volatility: float = 0.01,
    n_candles: int = 100
) -> pd.DataFrame:
    """Genera dataframe de prueba con características específicas."""
    
    # Precio inicial
    start_price = 1.0800
    prices = [start_price]
    
    # Generar precios con tendencia
    for i in range(n_candles - 1):
        if trend == 'uptrend':
            change = np.random.normal(0.0005, volatility)
        elif trend == 'downtrend':
            change = np.random.normal(-0.0005, volatility)
        else:  # neutral
            change = np.random.normal(0, volatility)
        
        new_price = prices[-1] * (1 + change)
        prices.append(new_price)
    
    # Crear OHLCV
    data = []
    for i, close_price in enumerate(prices):
        high = close_price + abs(np.random.normal(0, volatility))
        low = close_price - abs(np.random.normal(0, volatility))
        open_price = prices[i-1] if i > 0 else close_price
        
        data.append({
            'open': open_price,
            'high': max(high, open_price, close_price),
            'low': min(low, open_price, close_price),
            'close': close_price,
            'volume': np.random.randint(1000, 10000)
        })
    
    return pd.DataFrame(data)


def generate_sample_indicators(df: pd.DataFrame) -> Dict[str, Any]:
    """Genera indicadores técnicos de prueba."""
    
    close = df['close'].values
    
    return {
        'close_price': float(close[-1]),
        'prev_close_price': float(close[-2] if len(close) > 1 else close[-1]),
        'high_price': float(df['high'].max()),
        'low_price': float(df['low'].min()),
        'rsi': {
            'value': 45 + np.random.normal(0, 15),
            'prev_value': 45,
            'overbought': False,
            'oversold': False,
            'signal': 0
        },
        'macd': {
            'line': 0.0005,
            'signal': 0.0004,
            'histogram': 0.0001,
            'is_bullish': True
        },
        'bollinger': {
            'upper': close[-1] * 1.02,
            'middle': close[-1],
            'lower': close[-1] * 0.98,
            'price_position': 0.5
        },
        'ema': {
            'ema_9': close[-1] * 1.001,
            'ema_21': close[-1],
            'ema_50': close[-1] * 0.998
        },
        'stochastic': {
            'k': 50,
            'd': 48,
            'is_overbought': False,
            'is_oversold': False
        },
        'atr': {
            'value': close[-1] * 0.005
        },
        'adx': {
            'value': 25,
            'signal': 1,  # 1 = uptrend, -1 = downtrend
            'is_strong': True
        },
        'obv': {
            'value': 100000,
            'signal': 1
        },
        'ichimoku': {
            'tenkan': close[-1] * 1.001,
            'kijun': close[-1],
            'cloud_top': close[-1] * 1.005,
            'cloud_bottom': close[-1] * 0.995
        },
        'candle_ratio': {
            'body_ratio': 0.5
        }
    }


def load_test_config() -> Dict[str, Any]:
    """Carga configuración de prueba."""
    
    try:
        with open('config.json', 'r') as f:
            config = json.load(f)
    except FileNotFoundError:
        config = {
            'broker': 'quotex',
            'ml_settings': {
                'min_confidence': 0.65,
                'min_ml_win_probability': 0.62
            },
            'web_server': {
                'host': 'localhost',
                'port': 5000
            }
        }
    
    return config


def test_pattern_recognizer():
    """Test: PatternRecognizer"""
    
    print("\n" + "="*70)
    print("TEST 1: Pattern Recognizer")
    print("="*70)
    
    try:
        recognizer = PatternRecognizer()
        df = generate_sample_dataframe(trend='uptrend', volatility=0.01)
        
        # Test detección de patrones
        patterns = recognizer.detect_harmonic_patterns(df)
        print(f"✓ Patrones detectados: {len(patterns)}")
        for pattern, score in patterns.items():
            print(f"  • {pattern}: {score:.2f}")
        
        # Test S/R
        support, resistance = recognizer.detect_support_resistance(df)
        print(f"✓ Support: {support:.6f}")
        print(f"✓ Resistance: {resistance:.6f}")
        
        print("\n✓ PASSED: Pattern Recognizer\n")
        return True
    
    except Exception as e:
        print(f"\n✗ FAILED: Pattern Recognizer")
        print(f"Error: {e}\n")
        return False


def test_sentiment_analyzer():
    """Test: MarketSentimentAnalyzer"""
    
    print("="*70)
    print("TEST 2: Market Sentiment Analyzer")
    print("="*70)
    
    try:
        analyzer = MarketSentimentAnalyzer()
        
        # Test diferentes escenarios
        scenarios = [
            ('uptrend', 'uptrend'),
            ('downtrend', 'downtrend'),
            ('neutral', 'neutral')
        ]
        
        for trend, label in scenarios:
            df = generate_sample_dataframe(trend=trend)
            sentiment = analyzer.analyze_sentiment(df, 'EUR/USD')
            
            print(f"\n✓ Sentimiento ({label}):")
            print(f"  • Bullish: {sentiment['bullish_pressure']*100:.1f}%")
            print(f"  • Bearish: {sentiment['bearish_pressure']*100:.1f}%")
            print(f"  • Momentum: {sentiment['momentum']:.4f}")
            print(f"  • Volatility: {sentiment['volatility']:.4f}")
            
            # Test market phase detection
            phase = analyzer.get_market_phase(df)
            print(f"  • Market Phase: {phase.value}")
        
        print("\n✓ PASSED: Market Sentiment Analyzer\n")
        return True
    
    except Exception as e:
        print(f"\n✗ FAILED: Market Sentiment Analyzer")
        print(f"Error: {e}\n")
        return False


def test_ensemble_predictor():
    """Test: EnsemblePredictor"""
    
    print("="*70)
    print("TEST 3: Ensemble Predictor")
    print("="*70)
    
    try:
        predictor = EnsemblePredictor()
        
        test_cases = [
            (0.5, 0.6, 0.7, 0.65, "Strong signals"),
            (-0.3, 0.4, -0.2, 0.5, "Mixed signals"),
            (-0.8, -0.7, -0.6, -0.7, "Bearish consensus"),
            (0.9, 0.8, 0.7, 0.85, "Bullish consensus")
        ]
        
        for tech, ml, sent, patt, label in test_cases:
            direction, confidence = predictor.predict_direction(tech, ml, sent, patt)
            disagreement = predictor.get_model_disagreement(tech, ml, sent, patt)
            
            print(f"\n✓ {label}:")
            print(f"  • Direction: {direction}")
            print(f"  • Confidence: {confidence*100:.1f}%")
            print(f"  • Model Disagreement: {disagreement:.3f}")
        
        print("\n✓ PASSED: Ensemble Predictor\n")
        return True
    
    except Exception as e:
        print(f"\n✗ FAILED: Ensemble Predictor")
        print(f"Error: {e}\n")
        return False


def test_risk_manager():
    """Test: AdaptiveRiskManager"""
    
    print("="*70)
    print("TEST 4: Adaptive Risk Manager")
    print("="*70)
    
    try:
        manager = AdaptiveRiskManager(initial_risk_per_trade=0.02)
        
        test_cases = [
            (10000, 0.75, 0.01, 0.8, "High confidence, low volatility"),
            (10000, 0.55, 0.03, 0.2, "Low confidence, high volatility"),
            (5000, 0.65, 0.015, 0.5, "Medium everything")
        ]
        
        for balance, conf, vol, trend, label in test_cases:
            sizing = manager.calculate_position_size(balance, conf, vol, trend)
            should_trade = manager.should_trade(conf, 0.55, 0)
            
            print(f"\n✓ {label}:")
            print(f"  • Position Size: ${sizing['position_size']:.2f}")
            print(f"  • Risk %: {sizing['risk_percentage']:.2f}%")
            print(f"  • Risk/Reward: {sizing['risk_reward_ratio']:.2f}")
            print(f"  • Should Trade: {should_trade}")
        
        print("\n✓ PASSED: Adaptive Risk Manager\n")
        return True
    
    except Exception as e:
        print(f"\n✗ FAILED: Adaptive Risk Manager")
        print(f"Error: {e}\n")
        return False


def test_advanced_ai_engine():
    """Test: AdvancedAIEngine"""
    
    print("="*70)
    print("TEST 5: Advanced AI Engine (Complete Analysis)")
    print("="*70)
    
    try:
        config = load_test_config()
        engine = AdvancedAIEngine(config)
        
        # Test con diferentes escenarios
        scenarios = [
            ('EUR/USD', 'uptrend', 'Uptrend scenario'),
            ('GBP/USD', 'downtrend', 'Downtrend scenario'),
            ('USD/JPY', 'neutral', 'Neutral scenario')
        ]
        
        for asset, trend, label in scenarios:
            df = generate_sample_dataframe(trend=trend, volatility=0.015, n_candles=100)
            indicators = generate_sample_indicators(df)
            
            signal = engine.analyze_asset(
                asset=asset,
                df=df,
                indicators=indicators,
                account_balance=10000,
                recent_win_rate=0.55
            )
            
            if signal:
                print(f"\n✓ {label}:")
                print(f"  • Asset: {signal.asset}")
                print(f"  • Direction: {signal.direction}")
                print(f"  • Confidence: {signal.confidence*100:.1f}%")
                print(f"  • Strategy: {signal.strategy.value}")
                print(f"  • Market Phase: {signal.market_phase.value}")
                print(f"  • Technical Score: {signal.technical_score:.2f}")
                print(f"  • ML Score: {signal.ml_score:.2f}")
                print(f"  • Sentiment Score: {signal.sentiment_score:.2f}")
                print(f"  • Volatility: {signal.volatility_level:.4f}")
                print(f"  • Trend Strength: {signal.trend_strength:.2f}")
                print(f"  • Risk/Reward: {signal.risk_reward_ratio:.2f}")
            else:
                print(f"\n✓ {label}: No signal generated (normal)")
        
        print("\n✓ PASSED: Advanced AI Engine\n")
        return True
    
    except Exception as e:
        print(f"\n✗ FAILED: Advanced AI Engine")
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        print()
        return False


def test_integration_layer():
    """Test: Integration Layer"""
    
    print("="*70)
    print("TEST 6: Integration Layer")
    print("="*70)
    
    try:
        config = load_test_config()
        adapter = AISignalAdapter(config)
        
        # Test signal generation
        df = generate_sample_dataframe(trend='uptrend')
        indicators = generate_sample_indicators(df)
        
        signal = adapter.generate_signal_with_ai(
            asset='EUR/USD',
            df=df,
            indicators=indicators,
            is_otc=False,
            account_balance=10000,
            recent_win_rate=0.55
        )
        
        if signal:
            print(f"\n✓ Signal generated:")
            print(f"  • Type: {type(signal).__name__}")
            print(f"  • Keys: {len(signal)}")
            print(f"  • Direction: {signal['direction']}")
            print(f"  • Confidence: {signal['confidence']*100:.1f}%")
            
            # Test explanation
            explanation = adapter.get_signal_explanation('EUR/USD')
            print(f"\n✓ Signal explanation generated")
            
            # Test statistics
            stats = adapter.get_ai_statistics()
            print(f"\n✓ AI statistics:")
            print(f"  • Total signals: {stats['ai_performance'].get('total_signals', 0)}")
            print(f"  • Strategies: {len(stats['strategies_used'])}")
        
        print("\n✓ PASSED: Integration Layer\n")
        return True
    
    except Exception as e:
        print(f"\n✗ FAILED: Integration Layer")
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        print()
        return False


def run_all_tests():
    """Ejecuta todos los tests."""
    
    print("\n" + "╔" + "="*68 + "╗")
    print("║" + " "*15 + "ADVANCED AI ENGINE TEST SUITE" + " "*24 + "║")
    print("╚" + "="*68 + "╝\n")
    
    tests = [
        ("Pattern Recognizer", test_pattern_recognizer),
        ("Market Sentiment", test_sentiment_analyzer),
        ("Ensemble Predictor", test_ensemble_predictor),
        ("Risk Manager", test_risk_manager),
        ("AI Engine", test_advanced_ai_engine),
        ("Integration Layer", test_integration_layer)
    ]
    
    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n✗ FATAL ERROR in {name}: {e}\n")
            results.append((name, False))
    
    # Summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✓ PASSED" if result else "✗ FAILED"
        print(f"{status}: {name}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n" + "╔" + "="*68 + "╗")
        print("║" + " "*20 + "ALL TESTS PASSED!" + " "*31 + "║")
        print("║" + " "*15 + "Advanced AI Engine is ready to use" + " "*18 + "║")
        print("╚" + "="*68 + "╝\n")
        return 0
    else:
        print(f"\n⚠ {total - passed} test(s) failed. Review output above.\n")
        return 1


if __name__ == '__main__':
    sys.exit(run_all_tests())
