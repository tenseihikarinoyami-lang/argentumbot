"""
Test Fase 2 - Backtesting & Optimization
Script de prueba integral para validar funcionalidad de Phase 2.
"""

import sys
import json
import logging
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Cambiar codificación para Windows
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

def test_timeseries_db():
    """Test TimeSeriesDB module."""
    print("\n" + "="*60)
    print("TEST 1: TimeSeriesDB")
    print("="*60)
    
    try:
        from timeseries_db import TimeSeriesDB
        
        # Crear instancia
        db = TimeSeriesDB('test_timeseries.db')
        print("[OK] TimeSeriesDB inicializado")
        
        # Crear datos de prueba
        now = datetime.now()
        candles = []
        for i in range(100):
            ts = now - timedelta(minutes=100-i)
            candles.append({
                'timestamp': ts,
                'open': 1.1000 + i*0.0001,
                'high': 1.1020 + i*0.0001,
                'low': 1.0980 + i*0.0001,
                'close': 1.1010 + i*0.0001,
                'volume': 1000000
            })
        
        # Insertar datos
        db.insert_candles('EURUSD', 1, candles)
        print("[OK] Candles insertados")
        
        # Recuperar datos
        df = db.get_candles('EURUSD', 1, limit=50)
        if df is not None and len(df) == 50:
            print(f"[OK] Recuperados {len(df)} candles")
        
        # Obtener último candle
        latest = db.get_latest_candle('EURUSD', 1)
        if latest:
            print(f"[OK] Último candle: {latest['timestamp']} @ {latest['close']}")
        
        # Estadísticas
        stats = db.get_statistics('EURUSD', 1)
        if stats:
            print(f"[OK] Estadísticas: High={stats['high']:.4f}, Low={stats['low']:.4f}")
        
        # Tamaño BD
        size = db.get_db_size()
        print(f"[OK] Tamaño BD: {size}")
        
        # Limpiar archivo de test (cierre la conexión primero)
        del db
        import gc
        gc.collect()
        import time
        time.sleep(0.5)
        if os.path.exists('test_timeseries.db'):
            try:
                os.remove('test_timeseries.db')
            except:
                pass
        
        print("\n[PASS] TEST 1 COMPLETADO")
        return True
    
    except Exception as e:
        print(f"\n[FAIL] TEST 1: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_backtest_engine():
    """Test BacktestEngine module."""
    print("\n" + "="*60)
    print("TEST 2: BacktestEngine")
    print("="*60)
    
    try:
        from backtest_engine import BacktestEngine
        from signal_generator import SignalGenerator
        from ml_model import MLTradingModel
        
        # Cargar config
        with open('config.json', 'r') as f:
            config = json.load(f)
        
        # Crear instancias
        ml_model = MLTradingModel(config)
        signal_gen = SignalGenerator(config)
        backtest = BacktestEngine(config, ml_model, signal_gen)
        print("[OK] BacktestEngine inicializado")
        
        # Crear datos históricos simulados
        now = datetime.now()
        data = {
            'timestamp': [now - timedelta(minutes=100-i) for i in range(100)],
            'open': np.linspace(1.1000, 1.1100, 100) + np.random.randn(100)*0.0005,
            'high': np.linspace(1.1020, 1.1120, 100) + np.random.randn(100)*0.0005,
            'low': np.linspace(1.0980, 1.1080, 100) + np.random.randn(100)*0.0005,
            'close': np.linspace(1.1010, 1.1110, 100) + np.random.randn(100)*0.0005,
            'volume': np.ones(100) * 1000000
        }
        
        df = pd.DataFrame(data)
        df.set_index('timestamp', inplace=True)
        
        print(f"[OK] DataFrame creado con {len(df)} candles")
        
        # Ejecutar backtest
        stats = backtest.run_backtest(
            asset='EURUSD',
            dataframe=df,
            timeframe=1,
            initial_capital=1000.0,
            risk_per_trade=0.01,
            payout=0.85
        )
        
        print(f"[OK] Backtest completado")
        print(f"    Total trades: {stats.total_trades}")
        print(f"    Win rate: {stats.win_rate*100:.1f}%")
        print(f"    Net profit: ${stats.net_profit:.2f}")
        print(f"    Profit factor: {stats.profit_factor:.2f}")
        
        # Obtener resultados
        results = backtest.get_results()
        if results and 'stats' in results:
            print(f"[OK] Resultados obtenidos")
        
        print("\n[PASS] TEST 2 COMPLETADO")
        return True
    
    except Exception as e:
        print(f"\n[FAIL] TEST 2: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_hyperparameter_optimizer():
    """Test HyperparameterOptimizer module."""
    print("\n" + "="*60)
    print("TEST 3: HyperparameterOptimizer")
    print("="*60)
    
    try:
        from hyperparameter_optimizer import HyperparameterOptimizer
        from backtest_engine import BacktestEngine
        from signal_generator import SignalGenerator
        from ml_model import MLTradingModel
        
        # Cargar config
        with open('config.json', 'r') as f:
            config = json.load(f)
        
        # Crear instancias
        ml_model = MLTradingModel(config)
        signal_gen = SignalGenerator(config)
        backtest = BacktestEngine(config, ml_model, signal_gen)
        optimizer = HyperparameterOptimizer(backtest, config)
        print("[OK] HyperparameterOptimizer inicializado")
        
        # Crear datos
        now = datetime.now()
        data = {
            'timestamp': [now - timedelta(minutes=100-i) for i in range(100)],
            'open': np.linspace(1.1000, 1.1100, 100) + np.random.randn(100)*0.0005,
            'high': np.linspace(1.1020, 1.1120, 100) + np.random.randn(100)*0.0005,
            'low': np.linspace(1.0980, 1.1080, 100) + np.random.randn(100)*0.0005,
            'close': np.linspace(1.1010, 1.1110, 100) + np.random.randn(100)*0.0005,
            'volume': np.ones(100) * 1000000
        }
        df = pd.DataFrame(data)
        df.set_index('timestamp', inplace=True)
        
        # Definir espacio de búsqueda reducido
        search_space = {
            'ml_settings.min_confidence': [0.55, 0.60, 0.65]
        }
        
        # Ejecutar optimización
        result = optimizer.optimize(
            asset='EURUSD',
            dataframe=df,
            search_space=search_space,
            metric='win_rate',
            method='grid'
        )
        
        print(f"[OK] Optimización completada")
        print(f"    Mejores parámetros: {result['params']}")
        print(f"    Mejor score: {result['score']:.4f}")
        
        # Obtener reporte
        report = optimizer.get_optimization_report()
        print(f"[OK] Reporte: {report['total_iterations']} iteraciones")
        
        print("\n[PASS] TEST 3 COMPLETADO")
        return True
    
    except Exception as e:
        print(f"\n[FAIL] TEST 3: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_all_tests():
    """Ejecuta todos los tests."""
    print("\n" + "="*60)
    print("FASE 2 - SUITE COMPLETA DE TESTS")
    print("="*60)
    
    results = {
        'TimeSeriesDB': test_timeseries_db(),
        'BacktestEngine': test_backtest_engine(),
        'HyperparameterOptimizer': test_hyperparameter_optimizer()
    }
    
    print("\n" + "="*60)
    print("RESUMEN")
    print("="*60)
    
    for test_name, passed in results.items():
        status = "PASSED" if passed else "FAILED"
        print(f"{test_name}: {status}")
    
    total = len(results)
    passed = sum(1 for v in results.values() if v)
    
    print(f"\nTotal: {passed}/{total} tests")
    
    if passed == total:
        print("\n[SUCCESS] FASE 2 LISTA PARA PRODUCCION")
        return 0
    else:
        print(f"\n[WARNING] {total - passed} test(s) fallaron")
        return 1


if __name__ == '__main__':
    try:
        exit_code = run_all_tests()
        sys.exit(exit_code)
    except Exception as e:
        print(f"\n[ERROR] Fatal: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
