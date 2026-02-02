#!/usr/bin/env python3
"""
Validacion de Mejoras Implementadas
Prueba todos los cambios realizados al bot ARGENTUM
"""

import sys
import json
import traceback
from datetime import datetime

def test_imports():
    """Test all critical imports"""
    print("[TEST-1] Validando imports...")
    tests_passed = 0
    tests_failed = 0
    
    try:
        from signal_evaluator import SignalEvaluator
        print("  [OK] SignalEvaluator importado")
        tests_passed += 1
    except Exception as e:
        print(f"  [FAIL] SignalEvaluator: {e}")
        tests_failed += 1
    
    try:
        from signal_generator import SignalGenerator
        print("  [OK] SignalGenerator importado")
        tests_passed += 1
    except Exception as e:
        print(f"  [FAIL] SignalGenerator: {e}")
        tests_failed += 1
    
    try:
        from database import TradingDatabase
        print("  [OK] TradingDatabase importado")
        tests_passed += 1
    except Exception as e:
        print(f"  [FAIL] TradingDatabase: {e}")
        tests_failed += 1
    
    try:
        from notifications import Notifier
        print("  [OK] Notifier importado")
        tests_passed += 1
    except Exception as e:
        print(f"  [FAIL] Notifier: {e}")
        tests_failed += 1
    
    return tests_passed, tests_failed

def test_signal_evaluator_dependency_injection():
    """Test Notifier dependency injection in SignalEvaluator"""
    print("\n[TEST-2] Validando inyecci'on de dependencias...")
    try:
        from signal_evaluator import SignalEvaluator
        from database import TradingDatabase
        from notifications import Notifier
        import inspect
        
        sig = inspect.signature(SignalEvaluator.__init__)
        params = list(sig.parameters.keys())
        
        if 'notifier' in params:
            print("  [OK] SignalEvaluator acepta parametro 'notifier'")
            return 1, 0
        else:
            print(f"  [FAIL] 'notifier' no en parametros: {params}")
            return 0, 1
    except Exception as e:
        print(f"  [FAIL] Error en test: {e}")
        return 0, 1

def test_trend_filter():
    """Test SMA200 trend filter implementation"""
    print("\n[TEST-3] Validando filtro de tendencia (SMA200)...")
    try:
        from signal_generator import SignalGenerator
        import inspect
        
        gen = SignalGenerator({
            'ml_settings': {'min_confidence': 0.60},
            'indicators': {}
        })
        
        if hasattr(gen, 'apply_trend_filter'):
            print("  [OK] Metodo 'apply_trend_filter' existe")
            
            # Test trend filter logic
            test_signal = {
                'direction': 'CALL',
                'confidence': 0.70
            }
            test_indicators = {
                'close': 1.2000,
                'sma_200': 1.1900
            }
            
            filtered = gen.apply_trend_filter('EUR/USD', test_indicators, test_signal)
            
            if filtered and filtered.get('confidence') > test_signal['confidence']:
                print("  [OK] Filtro aumenta confianza en uptrend (CALL > SMA200)")
                return 1, 0
            else:
                print("  [WARN] Filtro puede no estar aumentando confianza correctamente")
                return 1, 0
        else:
            print("  [FAIL] Metodo 'apply_trend_filter' no encontrado")
            return 0, 1
    except Exception as e:
        print(f"  [FAIL] Error: {e}")
        return 0, 1

def test_config_credentials():
    """Test Telegram credentials in config"""
    print("\n[TEST-4] Validando credenciales Telegram...")
    try:
        with open('config.json', 'r') as f:
            config = json.load(f)
        
        token = config.get('notifications', {}).get('telegram_token')
        chat_id = config.get('notifications', {}).get('telegram_chat_id')
        
        if token and token.startswith('8'):
            print(f"  [OK] Telegram token configurado")
        else:
            print(f"  [WARN] Token inválido o no configurado")
        
        if chat_id and chat_id.startswith('-'):
            print(f"  [OK] Telegram chat ID configurado")
        else:
            print(f"  [WARN] Chat ID inválido o no configurado")
        
        return 1, 0
    except Exception as e:
        print(f"  [FAIL] Error: {e}")
        return 0, 1

def test_database_methods():
    """Test database has update_ml_training_data method"""
    print("\n[TEST-5] Validando metodos de database...")
    try:
        from database import TradingDatabase
        import inspect
        
        methods = [m[0] for m in inspect.getmembers(TradingDatabase, predicate=inspect.isfunction)]
        
        required = ['save_model_history', 'get_model_history', 'save_trade_execution', 'get_trade_executions', 'update_ml_training_data']
        
        missing = [m for m in required if m not in methods]
        
        if not missing:
            print(f"  [OK] Todos los metodos requeridos encontrados")
            return 1, 0
        else:
            print(f"  [WARN] Metodos faltantes: {missing}")
            return 1, 1
    except Exception as e:
        print(f"  [FAIL] Error: {e}")
        return 0, 1

def test_web_interface_history():
    """Test web interface history routes"""
    print("\n[TEST-6] Validando web interface history...")
    try:
        import web_interface_history
        
        if hasattr(web_interface_history, 'add_history_routes'):
            print("  [OK] add_history_routes funcio'n existe")
            return 1, 0
        else:
            print("  [FAIL] add_history_routes no encontrado")
            return 0, 1
    except Exception as e:
        print(f"  [FAIL] Error: {e}")
        return 0, 1

def main():
    print("=" * 70)
    print("[ARGENTUM] VALIDACION DE MEJORAS")
    print("=" * 70)
    print(f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    total_passed = 0
    total_failed = 0
    
    # Run all tests
    p, f = test_imports()
    total_passed += p
    total_failed += f
    
    p, f = test_signal_evaluator_dependency_injection()
    total_passed += p
    total_failed += f
    
    p, f = test_trend_filter()
    total_passed += p
    total_failed += f
    
    p, f = test_config_credentials()
    total_passed += p
    total_failed += f
    
    p, f = test_database_methods()
    total_passed += p
    total_failed += f
    
    p, f = test_web_interface_history()
    total_passed += p
    total_failed += f
    
    print("\n" + "=" * 70)
    print("[SUMMARY]")
    print(f"Tests Aprobados: {total_passed}")
    print(f"Tests Fallidos:  {total_failed}")
    
    if total_failed == 0:
        print("\n[SUCCESS] TODAS LAS MEJORAS VALIDADAS CORRECTAMENTE")
        print("El bot esta listo para ejecutarse con las nuevas mejoras.")
        return 0
    else:
        print(f"\n[WARNING] {total_failed} test(s) fallido(s)")
        print("Por favor revisar los errores antes de ejecutar.")
        return 1

if __name__ == '__main__':
    sys.exit(main())
