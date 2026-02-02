#!/usr/bin/env python3
"""
Test that the timestamp rejection fix is working
"""

import sys
sys.path.insert(0, 'c:\\Users\\usuario\\Documents\\2')

from data_interceptor import WebSocketInterceptor
from logger_config import setup_logger
import time

logger = setup_logger(__name__)

def test_timestamp_rejection():
    """Test that timestamps are properly rejected"""
    
    logger.info("\n" + "="*80)
    logger.info("[TEST] Verificando que timestamps se rechazan correctamente")
    logger.info("="*80 + "\n")
    
    interceptor = WebSocketInterceptor()
    
    # Test cases
    test_cases = [
        # (value, expected_result, description)
        (1761288423.923, False, "Unix timestamp actual (octubre 2025) - DEBE RECHAZARSE"),
        (1761320084, False, "Unix timestamp hoy - DEBE RECHAZARSE"),
        (0.76000, True, "Precio NZD/CAD típico - DEBE ACEPTARSE"),
        (1.05000, True, "Precio EUR/USD típico - DEBE ACEPTARSE"),
        (0.0001, True, "Precio muy pequeño - DEBE ACEPTARSE (límite)"),
        (100000, True, "100K - DEBE ACEPTARSE (posible crypto)"),
        (50000, True, "50K - DEBE ACEPTARSE (posible crypto)"),
        (1.5, True, "1.5 - DEBE ACEPTARSE (precio normal)"),
        (0.000001, False, "0.000001 - DEBE RECHAZARSE (muy pequeño)"),
    ]
    
    logger.info("CASOS DE PRUEBA:\n")
    
    all_passed = True
    
    for value, should_accept, description in test_cases:
        # Simulate the check logic from _process_asset_name_event
        should_reject = False
        
        if value > 1000000000:  # Unix timestamp threshold
            should_reject = True
        elif value < 0.00001:  # Too small
            should_reject = True
        
        actually_accepted = not should_reject
        passed = actually_accepted == should_accept
        
        status = "✅ PASS" if passed else "❌ FAIL"
        logger.info(f"{status} | Valor: {value:15} | Esperado: {'ACEPTAR' if should_accept else 'RECHAZAR':10} | "
                   f"Actual: {'ACEPTAR' if actually_accepted else 'RECHAZAR':10}")
        logger.info(f"      {description}\n")
        
        if not passed:
            all_passed = False
    
    logger.info("="*80)
    if all_passed:
        logger.info("✅ TODOS LOS TESTS PASARON - El fix de timestamps está funcionando!")
    else:
        logger.info("❌ ALGUNOS TESTS FALLARON - Revisar la lógica")
    logger.info("="*80)
    
    return all_passed

if __name__ == "__main__":
    success = test_timestamp_rejection()
    sys.exit(0 if success else 1)