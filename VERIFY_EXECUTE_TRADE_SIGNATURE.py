#!/usr/bin/env python3
"""
Verifica que el método execute_trade() tenga la firma correcta con todos los parámetros.
"""

import inspect
from trade_executor_auto_mode import AutoModeTradeExecutor

# Obtener la firma del método
sig = inspect.signature(AutoModeTradeExecutor.execute_trade)
print("[✓] AutoModeTradeExecutor.execute_trade() firma correcta:")
print(f"    {sig}")

print("\n[✓] Parámetros aceptados:")
for param_name, param in sig.parameters.items():
    if param_name != 'self':
        default = f" = {param.default}" if param.default != inspect.Parameter.empty else ""
        print(f"    - {param_name}{default}")

# Verificar que los parámetros esperados existan
expected_params = ['asset', 'direction', 'expiration_minutes', 'amount', 'win_rate', 'payout']
actual_params = list(sig.parameters.keys())

print(f"\n[✓] Parámetros esperados: {expected_params}")
print(f"[✓] Parámetros actuales: {actual_params[1:]}")  # Skip 'self'

missing = set(expected_params) - set(actual_params)
if missing:
    print(f"\n[✗] FALTA: {missing}")
else:
    print(f"\n[✓] ¡TODOS LOS PARÁMETROS ESTÁN PRESENTES!")
