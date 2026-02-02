"""
Integration Test: AssetRotationManager en main.py
Simula el flujo de una operación de trading con rotación
"""

import sys
import io
from datetime import datetime

# Fix encoding
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from asset_rotation_manager import AssetRotationManager
from logger_config import setup_logger

logger = setup_logger(__name__)

def test_integration():
    """
    Simula el flujo que seguirá en main.py:
    1. Inicializar rotation_manager
    2. Validar señal (can_execute_signal)
    3. Registrar operación (register_operation)
    4. Cerrar operación (close_operation)
    5. Verificar estado
    """
    
    print("\n" + "="*80)
    print("ASSET ROTATION MANAGER - INTEGRATION TEST IN main.py")
    print("="*80)
    
    # PASO 1: INICIALIZAR (lo que hace __init__ en TradingBot)
    print("\n[1] Inicializando AssetRotationManager en TradingBot...")
    rotation_manager = AssetRotationManager(
        max_operations_per_rotation=3,
        ml_confidence_threshold=0.65
    )
    print("✅ AssetRotationManager inicializado")
    
    # PASO 2: SIMULAR process_signal_candidate
    print("\n[2] Simulando process_signal_candidate para EURUSD...")
    
    asset = "EURUSD"
    ml_confidence = 0.78  # ML probability de la señal
    
    # Validar que se puede ejecutar la señal
    can_execute, reason = rotation_manager.can_execute_signal(asset, ml_confidence)
    print(f"   can_execute_signal('{asset}', {ml_confidence:.2f}): {can_execute}")
    if not can_execute:
        print(f"   ❌ Motivo: {reason}")
        return False
    
    # Registrar operación
    operation_id = f"{asset}_{int(datetime.now().timestamp() * 1000)}"
    success = rotation_manager.register_operation(
        asset=asset,
        operation_id=operation_id,
        direction="CALL",
        entry_price=1.0850,
        ml_confidence=ml_confidence,
        timeframe_minutes=1
    )
    
    if not success:
        print(f"   ❌ No se pudo registrar operación")
        return False
    
    print(f"   ✅ Operación registrada: {operation_id}")
    print(f"      Asset: {asset} | Direction: CALL | Entry: 1.0850")
    print(f"      ML Confidence: {ml_confidence*100:.0f}%")
    
    # PASO 3: SIMULAR handle_signal_result
    print(f"\n[3] Simulando handle_signal_result para {asset}...")
    
    result = "win"  # La operación ganó
    
    # Cerrar operación en rotation manager
    rotation_manager.close_operation(
        asset=asset,
        operation_id=operation_id,
        result=result,
        exit_price=1.0860
    )
    
    print(f"   ✅ Operación cerrada: {result.upper()}")
    print(f"      Exit Price: 1.0860")
    
    # Verificar progreso
    progress = rotation_manager.get_rotation_progress(asset)
    print(f"   📊 Progreso de rotación: {progress['operations_count']}/{progress['max_operations']}")
    
    # PASO 4: SEGUNDA SEÑAL
    print(f"\n[4] Segunda señal para {asset} (ML 82%)...")
    ml_confidence_2 = 0.82
    
    can_execute, reason = rotation_manager.can_execute_signal(asset, ml_confidence_2)
    if not can_execute:
        print(f"   ❌ {reason}")
        return False
    
    operation_id_2 = f"{asset}_2_{int(datetime.now().timestamp() * 1000)}"
    success = rotation_manager.register_operation(
        asset=asset,
        operation_id=operation_id_2,
        direction="PUT",
        entry_price=1.0851,
        ml_confidence=ml_confidence_2,
        timeframe_minutes=1
    )
    
    if not success:
        print(f"   ❌ No se pudo registrar operación")
        return False
    
    print(f"   ✅ Operación registrada: {operation_id_2}")
    progress = rotation_manager.get_rotation_progress(asset)
    print(f"   📊 Progreso: {progress['operations_count']}/{progress['max_operations']}")
    
    # Cerrar esta operación también
    rotation_manager.close_operation(
        asset=asset,
        operation_id=operation_id_2,
        result="win",
        exit_price=1.0840
    )
    
    print(f"   ✅ Operación cerrada: WIN")
    progress = rotation_manager.get_rotation_progress(asset)
    print(f"   📊 Progreso: {progress['operations_count']}/{progress['max_operations']}")
    
    # PASO 5: TERCERA SEÑAL
    print(f"\n[5] Tercera señal para {asset} (ML 71%)...")
    ml_confidence_3 = 0.71
    
    can_execute, reason = rotation_manager.can_execute_signal(asset, ml_confidence_3)
    if not can_execute:
        print(f"   ❌ {reason}")
        return False
    
    operation_id_3 = f"{asset}_3_{int(datetime.now().timestamp() * 1000)}"
    success = rotation_manager.register_operation(
        asset=asset,
        operation_id=operation_id_3,
        direction="CALL",
        entry_price=1.0852,
        ml_confidence=ml_confidence_3,
        timeframe_minutes=1
    )
    
    if not success:
        print(f"   ❌ No se pudo registrar operación")
        return False
    
    print(f"   ✅ Operación registrada: {operation_id_3}")
    progress = rotation_manager.get_rotation_progress(asset)
    print(f"   📊 Progreso: {progress['operations_count']}/{progress['max_operations']}")
    
    if progress['rotation_complete']:
        print(f"   ⚠️ ¡ROTACIÓN COMPLETA! {asset} ha alcanzado el límite de 3/3")
    
    # PASO 6: INTENTAR CUARTA SEÑAL (debe ser rechazada)
    print(f"\n[6] Intentando cuarta señal para {asset} (ML 85%)...")
    ml_confidence_4 = 0.85
    
    can_execute, reason = rotation_manager.can_execute_signal(asset, ml_confidence_4)
    if can_execute:
        print(f"   ❌ ERROR: ¡Se debería rechazar la 4ta señal!")
        return False
    
    print(f"   ✅ Correctamente rechazada: {reason}")
    
    # PASO 7: REPORTE FINAL
    print(f"\n[7] Reporte final del sistema...")
    report = rotation_manager.get_status_report()
    print(report)
    
    print("\n" + "="*80)
    print("✅ INTEGRATION TEST PASSED - AssetRotationManager funcionando correctamente")
    print("="*80)
    
    return True


if __name__ == "__main__":
    try:
        success = test_integration()
        exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
