#!/usr/bin/env python3
"""
Quick verification script to confirm the fixes applied.
"""

import sys
import os

print("=" * 70)
print("VERIFICACION DE FIXES APLICADOS - 30 DIC 2025")
print("=" * 70)

# Fix 1: Check add_signal_to_monitor signature
print("\n[1/2] Verificando fix: add_signal_to_monitor con parametro 'notified'")
print("-" * 70)

try:
    from signal_evaluator import SignalEvaluator
    import inspect
    
    sig = inspect.signature(SignalEvaluator.add_signal_to_monitor)
    params = list(sig.parameters.keys())
    
    if 'notified' in params:
        print("[OK] Parametro 'notified' presente en add_signal_to_monitor")
        print("   Parametros: " + str(params))
    else:
        print("[ERROR] Parametro 'notified' FALTANTE en add_signal_to_monitor")
        print("   Parametros encontrados: " + str(params))
        sys.exit(1)
except Exception as e:
    print("[ERROR] al verificar: " + str(e))
    sys.exit(1)

# Fix 2: Check ML model feature handling
print("\n[2/2] Verificando fix: Feature selection en prediccion ML")
print("-" * 70)

try:
    from ml_model import MLTradingModel
    import inspect
    
    # Check if _feature_selector is initialized
    config = {'ml_settings': {'min_ml_win_probability': 0.60}}
    model = MLTradingModel(config)
    
    # Check init
    if hasattr(model, '_feature_selector') and hasattr(model, '_selected_feature_indices'):
        print("[OK] Atributos _feature_selector y _selected_feature_indices inicializados")
    else:
        print("[ERROR] Faltan atributos para feature selection")
        sys.exit(1)
    
    # Check if feature selection is applied in prediction
    source = inspect.getsource(MLTradingModel.evaluate_and_adjust_signal)
    if 'self._feature_selector' in source and 'transform' in source:
        print("[OK] Feature selector se aplica en evaluate_and_adjust_signal")
    else:
        print("[ERROR] Feature selector NO se aplica en prediccion")
        sys.exit(1)
        
except Exception as e:
    print("[ERROR] al verificar: " + str(e))
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Check main.py calls
print("\n[EXTRA] Verificando llamadas en main.py")
print("-" * 70)

try:
    with open('main.py', 'r') as f:
        content = f.read()
    
    # Check if notified=notify is passed
    if 'notified=notify' in content:
        print("[OK] main.py pasa notified=notify a add_signal_to_monitor")
    else:
        print("[ERROR] main.py NO pasa notified a add_signal_to_monitor")
        # Try to find the line
        lines = content.split('\n')
        for i, line in enumerate(lines):
            if 'add_signal_to_monitor' in line:
                print("   Linea " + str(i+1) + ": " + line.strip())
        sys.exit(1)
        
except Exception as e:
    print("[ERROR]: " + str(e))
    sys.exit(1)

print("\n" + "=" * 70)
print("OK: TODOS LOS FIXES VERIFICADOS EXITOSAMENTE")
print("=" * 70)
print("\nPROMIOS PASOS:")
print("   1. Reiniciar el bot")
print("   2. Las senales deberian generarse sin errores ML")
print("   3. Las operaciones deberian ejecutarse cuando signals[notify] = True")
print("\n")
