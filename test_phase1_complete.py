"""
Test Completo de FASE 1 - Verifica TradeExecutor, OperationModes y WebInterfaceV2
"""

import sys
import json
import logging
from datetime import datetime
from typing import Dict, Any

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Mock del BrokerCapture para testing
class MockBroker:
    """Mock del broker para testing sin necesidad de conexión real."""
    
    def get_current_chart_asset(self):
        return "EUR/USD"
    
    def change_asset_on_chart(self, asset):
        logger.info(f"[MOCK-BROKER] Cambiando a {asset}")
        return True
    
    def get_current_price(self, asset):
        return 1.0850
    
    def get_asset_payout(self, asset):
        return 87.0
    
    def place_trade(self, asset, direction, amount, timeframe):
        logger.info(f"[MOCK-BROKER] Ejecutando: {asset} {direction} {amount}")
        return 12345  # Trade ID
    
    def get_trade_result(self, trade_id):
        return {
            'result': 'win',
            'profit_loss': 50.0
        }


# Test 1: TradeExecutor
def test_trade_executor():
    """Test del módulo TradeExecutor."""
    logger.info("\n" + "="*60)
    logger.info("[TEST-1] TESTING TRADEEXECUTOR")
    logger.info("="*60)
    
    try:
        from trade_executor import TradeExecutor
        
        config = {
            'assets': ['EUR/USD', 'GBP/USD'],
            'ml_settings': {'min_confidence': 0.60},
            'risk_management': {
                'total_capital': 1000.0,
                'risk_per_trade': 0.01
            }
        }
        
        broker = MockBroker()
        executor = TradeExecutor(broker, config)
        
        # Test signal
        signal = {
            'asset': 'EUR/USD',
            'direction': 'CALL',
            'confidence': 0.75,
            'entry_price': 1.0850,
            'expiration_minutes': 5,
            'payout': 87.0,
            'indicators_summary': {}
        }
        
        logger.info("[TEST-1] Ejecutando operación...")
        success, trade_id = executor.execute_trade(signal)
        
        if success and trade_id:
            logger.info(f"[TEST-1] ✅ Operación ejecutada exitosamente. Trade ID: {trade_id}")
            
            # Test obtener resultado
            result = executor.get_trade_result(trade_id)
            logger.info(f"[TEST-1] ✅ Resultado obtenido: {result.get('result')}")
            
            # Test estadísticas
            stats = executor.get_stats()
            logger.info(f"[TEST-1] ✅ Estadísticas: {stats}")
            
            return True
        else:
            logger.error("[TEST-1] ❌ Error ejecutando operación")
            return False
            
    except Exception as e:
        logger.error(f"[TEST-1] ❌ Error en test: {e}")
        import traceback
        traceback.print_exc()
        return False


# Test 2: OperationModeManager
def test_operation_modes():
    """Test del módulo OperationModeManager."""
    logger.info("\n" + "="*60)
    logger.info("[TEST-2] TESTING OPERATIONMODEMANAGER")
    logger.info("="*60)
    
    try:
        from operation_modes import OperationModeManager, OperationMode
        
        config = {
            'ml_settings': {'min_confidence': 0.60},
            'risk_management': {'total_capital': 1000.0}
        }
        
        manager = OperationModeManager(config)
        
        # Test 1: Verificar modo inicial
        current = manager.get_current_mode()
        logger.info(f"[TEST-2] Modo inicial: {current.value}")
        assert current == OperationMode.MONITOR, "Modo inicial debe ser MONITOR"
        logger.info("[TEST-2] ✅ Modo inicial correcto")
        
        # Test 2: Cambiar a AUTO
        logger.info("[TEST-2] Cambiando a AUTO...")
        success = manager.set_mode(OperationMode.AUTO, capital=1000.0, risk_per_trade=0.01)
        assert success, "Fallo cambiando a AUTO"
        logger.info("[TEST-2] ✅ Cambio a AUTO exitoso")
        
        # Test 3: Obtener información del modo
        info = manager.get_mode_info()
        logger.info(f"[TEST-2] Información del modo: {info}")
        logger.info("[TEST-2] ✅ Info del modo obtenida")
        
        # Test 4: Procesar una señal
        signal = {
            'asset': 'EUR/USD',
            'direction': 'CALL',
            'confidence': 0.75
        }
        result = manager.process_signal(signal)
        logger.info(f"[TEST-2] Resultado procesamiento: {result}")
        logger.info("[TEST-2] ✅ Señal procesada")
        
        # Test 5: Validar configuración AUTO
        valid, msg = manager.validate_auto_mode_config()
        logger.info(f"[TEST-2] Validación AUTO: {msg}")
        assert valid, "Configuración AUTO inválida"
        logger.info("[TEST-2] ✅ Validación AUTO correcta")
        
        return True
        
    except Exception as e:
        logger.error(f"[TEST-2] ❌ Error en test: {e}")
        import traceback
        traceback.print_exc()
        return False


# Test 3: WebInterfaceV2
def test_web_interface_v2():
    """Test del módulo WebInterfaceV2."""
    logger.info("\n" + "="*60)
    logger.info("[TEST-3] TESTING WEBINTERFACE V2")
    logger.info("="*60)
    
    try:
        from web_interface_v2 import WebInterfaceV2
        
        logger.info("[TEST-3] Inicializando WebInterfaceV2...")
        web = WebInterfaceV2(host='localhost', port=5001)
        logger.info("[TEST-3] ✅ WebInterfaceV2 inicializado")
        
        # Test 1: Actualizar estado
        logger.info("[TEST-3] Actualizando estado...")
        web.update_state('balance', 1500.0)
        web.update_state('winrate', 0.70)
        logger.info("[TEST-3] ✅ Estado actualizado")
        
        # Test 2: Añadir señal
        logger.info("[TEST-3] Añadiendo señal...")
        signal = {
            'asset': 'EUR/USD',
            'direction': 'CALL',
            'confidence': 0.85,
            'timeframe': 5
        }
        web.add_signal(signal)
        logger.info("[TEST-3] ✅ Señal añadida")
        
        # Test 3: Verificar estado
        state = web.bot_state
        logger.info(f"[TEST-3] Estado actual: {state}")
        logger.info("[TEST-3] ✅ Estado verificado")
        
        return True
        
    except Exception as e:
        logger.error(f"[TEST-3] ❌ Error en test: {e}")
        import traceback
        traceback.print_exc()
        return False


# Test 4: Integración completa
def test_phase1_integration():
    """Test de integración completa de FASE 1."""
    logger.info("\n" + "="*60)
    logger.info("[TEST-4] TESTING PHASE1 INTEGRATION")
    logger.info("="*60)
    
    try:
        from phase1_integration import Phase1System
        
        # Mock del bot
        class MockBot:
            def __init__(self):
                self.broker = MockBroker()
        
        config = {
            'assets': ['EUR/USD', 'GBP/USD'],
            'ml_settings': {'min_confidence': 0.60},
            'risk_management': {
                'total_capital': 1000.0,
                'risk_per_trade': 0.01
            },
            'web_server': {
                'host': 'localhost',
                'port': 5000
            }
        }
        
        bot = MockBot()
        
        logger.info("[TEST-4] Inicializando Phase1System...")
        phase1 = Phase1System(bot, config)
        logger.info("[TEST-4] ✅ Phase1System inicializado")
        
        # Test 1: Procesar señal en MONITOR
        logger.info("[TEST-4] Procesando señal en MONITOR...")
        signal = {
            'asset': 'EUR/USD',
            'direction': 'CALL',
            'confidence': 0.75,
            'entry_price': 1.0850,
            'expiration_minutes': 5,
            'payout': 87.0,
            'indicators_summary': {}
        }
        result = phase1.process_signal_with_mode(signal)
        logger.info("[TEST-4] ✅ Señal procesada en MONITOR")
        
        # Test 2: Cambiar a AUTO
        logger.info("[TEST-4] Cambiando a AUTO...")
        success = phase1.set_operation_mode('auto', capital=1000.0)
        assert success, "Fallo cambiando a AUTO"
        logger.info("[TEST-4] ✅ Cambio a AUTO exitoso")
        
        # Test 3: Procesar señal en AUTO
        logger.info("[TEST-4] Procesando señal en AUTO...")
        result = phase1.process_signal_with_mode(signal)
        logger.info("[TEST-4] ✅ Señal procesada en AUTO")
        
        # Test 4: Obtener estadísticas
        stats = phase1.get_execution_stats()
        logger.info(f"[TEST-4] Estadísticas: {stats}")
        logger.info("[TEST-4] ✅ Estadísticas obtenidas")
        
        # Test 5: Obtener información de modos
        info = phase1.get_mode_info()
        logger.info(f"[TEST-4] Info del modo actual: {info}")
        logger.info("[TEST-4] ✅ Info del modo obtenida")
        
        return True
        
    except Exception as e:
        logger.error(f"[TEST-4] ❌ Error en test: {e}")
        import traceback
        traceback.print_exc()
        return False


# Ejecutar todos los tests
def run_all_tests():
    """Ejecuta todos los tests."""
    logger.info("\n" + "╔" + "="*58 + "╗")
    logger.info("║" + " "*10 + "TESTING PHASE 1 - AUTONOMOUS TRADING" + " "*13 + "║")
    logger.info("╚" + "="*58 + "╝\n")
    
    results = {
        'TradeExecutor': test_trade_executor(),
        'OperationModes': test_operation_modes(),
        'WebInterfaceV2': test_web_interface_v2(),
        'Phase1Integration': test_phase1_integration()
    }
    
    # Resumen
    logger.info("\n" + "="*60)
    logger.info("RESUMEN DE TESTS")
    logger.info("="*60)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASSED" if result else "❌ FAILED"
        logger.info(f"{test_name:<25} {status}")
    
    logger.info("="*60)
    logger.info(f"Total: {passed}/{total} tests passed")
    logger.info("="*60 + "\n")
    
    if passed == total:
        logger.info("🎉 ¡TODOS LOS TESTS PASARON!")
        return True
    else:
        logger.error(f"❌ {total - passed} test(s) fallaron")
        return False


if __name__ == '__main__':
    success = run_all_tests()
    sys.exit(0 if success else 1)
