import sys
sys.path.insert(0, '.')

tests_passed = []
tests_failed = []

try:
    from operation_modes import OperationMode, OperationModeManager
    tests_passed.append('operation_modes module')
except Exception as e:
    tests_failed.append(f'operation_modes: {e}')

try:
    from phase1_integration import Phase1System
    tests_passed.append('phase1_integration module')
except Exception as e:
    tests_failed.append(f'phase1_integration: {e}')

try:
    from deep_learning_lstm import LSTMPredictor
    tests_passed.append('deep_learning_lstm module')
except Exception as e:
    tests_failed.append(f'deep_learning_lstm: {e}')

try:
    from reinforcement_learning_agent import RLAgent
    tests_passed.append('reinforcement_learning_agent module')
except Exception as e:
    tests_failed.append(f'reinforcement_learning_agent: {e}')

try:
    from state_persistence import save_bot_state, load_bot_state
    tests_passed.append('state_persistence module')
except Exception as e:
    tests_failed.append(f'state_persistence: {e}')

try:
    from trade_executor import TradeExecutor
    tests_passed.append('trade_executor module')
except Exception as e:
    tests_failed.append(f'trade_executor: {e}')

print('\n=== ESTADO DE INTEGRACION ===')
for t in tests_passed:
    print(f'[PASS] {t}')
for t in tests_failed:
    print(f'[FAIL] {t}')

print(f'\n[PASS] APROBADOS: {len(tests_passed)}/6')
print(f'[FAIL] FALLIDOS: {len(tests_failed)}/6')

if len(tests_failed) == 0:
    print('\n[OK] TODO ESTA INTEGRADO CORRECTAMENTE!')
else:
    print('\n[WARNING] Hay problemas de integracion a resolver')
