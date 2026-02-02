#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para probar la integracion del sistema de historial
"""

import sys
import time
import json
from datetime import datetime

def test_imports():
    """Verifica que todos los imports funcionan"""
    print("\n" + "="*70)
    print("TEST 1: Verificando imports...")
    print("="*70)
    
    try:
        from history_tracker import HistoryTracker
        print("[OK] history_tracker.HistoryTracker importado")
    except ImportError as e:
        print(f"[ERROR] No se pudo importar HistoryTracker: {e}")
        return False
    
    try:
        from history_api_sync import integrate_history_api, create_history_middleware
        print("[OK] history_api_sync importado (integrate_history_api, create_history_middleware)")
    except ImportError as e:
        print(f"[ERROR] No se pudo importar history_api_sync: {e}")
        return False
    
    try:
        from main import TradingBot
        print("[OK] main.TradingBot importado")
    except ImportError as e:
        print(f"[ERROR] No se pudo importar TradingBot: {e}")
        return False
    
    return True


def test_history_tracker():
    """Prueba basica del HistoryTracker"""
    print("\n" + "="*70)
    print("TEST 2: Probando HistoryTracker...")
    print("="*70)
    
    try:
        from history_tracker import HistoryTracker
        
        tracker = HistoryTracker(db_path='test_history.db')
        print("[OK] HistoryTracker inicializado")
        
        # Crear un trade de prueba
        trade_id = tracker.save_trade_execution({
            'asset': 'TEST/USD',
            'direction': 'CALL',
            'entry_price': 100.00,
            'entry_time': datetime.now(),
            'confidence': 0.85
        })
        
        if trade_id:
            print(f"[OK] Trade creado: ID={trade_id}")
        else:
            print("[ERROR] No se pudo crear trade")
            return False
        
        # Actualizar el trade
        success = tracker.update_trade_exit(trade_id, {
            'exit_price': 101.00,
            'exit_time': datetime.now(),
            'result': 'WIN',
            'profit': 10.00
        })
        
        if success:
            print(f"[OK] Trade actualizado exitosamente")
        else:
            print("[ERROR] No se pudo actualizar trade")
            return False
        
        # Obtener historial
        trades = tracker.get_trades_history(limit=10)
        print(f"[OK] Historial obtenido: {len(trades)} trades")
        
        # Calcular estadisticas
        stats = tracker.calculate_statistics(trades)
        print(f"[OK] Estadisticas:")
        print(f"     Total: {stats['total']}")
        print(f"     Ganadores: {stats['wins']}")
        print(f"     Perdedores: {stats['losses']}")
        print(f"     Win Rate: {stats['win_rate']:.2f}%")
        
        return True
        
    except Exception as e:
        print(f"[ERROR] {e}")
        import traceback
        traceback.print_exc()
        return False


def test_middleware():
    """Prueba el middleware del historial"""
    print("\n" + "="*70)
    print("TEST 3: Probando History Middleware...")
    print("="*70)
    
    try:
        from history_tracker import HistoryTracker
        from history_api_sync import create_history_middleware
        
        tracker = HistoryTracker(db_path='test_history.db')
        middleware = create_history_middleware(tracker)
        
        print("[OK] Middleware creado")
        
        # Simular ejecucion de trade
        trade_id = middleware.log_trade_execution({
            'asset': 'EUR/USD',
            'direction': 'PUT',
            'entry_price': 1.0750,
            'entry_time': datetime.now(),
            'confidence': 0.80
        })
        
        if trade_id:
            print(f"[OK] Trade registrado via middleware: ID={trade_id}")
        else:
            print("[ERROR] No se pudo registrar trade")
            return False
        
        # Simular resultado
        success = middleware.log_trade_result(trade_id, {
            'exit_price': 1.0760,
            'exit_time': datetime.now(),
            'result': 'LOSS',
            'profit': -5.00
        })
        
        if success:
            print(f"[OK] Resultado registrado via middleware")
        else:
            print("[ERROR] No se pudo registrar resultado")
            return False
        
        return True
        
    except Exception as e:
        print(f"[ERROR] {e}")
        import traceback
        traceback.print_exc()
        return False


def test_flask_integration():
    """Verifica que Flask puede integrar la API de historial"""
    print("\n" + "="*70)
    print("TEST 4: Probando Flask Integration...")
    print("="*70)
    
    try:
        from flask import Flask
        from history_api_sync import integrate_history_api
        from history_tracker import HistoryTracker
        from database import TradingDatabase
        
        # Crear app Flask de prueba
        app = Flask(__name__)
        
        # Crear dependencias
        tracker = HistoryTracker(db_path='test_history.db')
        database = TradingDatabase(db_path='test_trading.db')
        
        # Integrar API
        integrate_history_api(app, database, tracker)
        print("[OK] API de historial integrada en Flask")
        
        # Verificar que las rutas se crearon
        routes = [rule.rule for rule in app.url_map.iter_rules() if 'history' in rule.rule]
        if routes:
            print(f"[OK] Rutas de historial creadas: {len(routes)} rutas")
            for route in routes:
                print(f"     - {route}")
        else:
            print("[WARN] No se encontraron rutas de historial")
        
        return True
        
    except Exception as e:
        print(f"[ERROR] {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Ejecuta todos los tests"""
    print("\n" + "="*70)
    print("PRUEBA DE INTEGRACION DEL SISTEMA DE HISTORIAL")
    print("="*70)
    
    tests = [
        ("Imports", test_imports),
        ("HistoryTracker", test_history_tracker),
        ("Middleware", test_middleware),
        ("Flask Integration", test_flask_integration),
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results[test_name] = result
        except Exception as e:
            print(f"\n[ERROR CRITICO] {test_name} fallo: {e}")
            import traceback
            traceback.print_exc()
            results[test_name] = False
    
    # Resumen
    print("\n" + "="*70)
    print("RESUMEN DE PRUEBAS")
    print("="*70)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, result in results.items():
        status = "[PASS]" if result else "[FAIL]"
        print(f"{status} {test_name}")
    
    print(f"\nTotal: {passed}/{total} pruebas exitosas")
    
    if passed == total:
        print("\n!EXITO! Sistema de historial completamente integrado")
        return 0
    else:
        print(f"\n!ADVERTENCIA! {total - passed} prueba(s) fallaron")
        return 1


if __name__ == '__main__':
    exit_code = main()
    sys.exit(exit_code)
