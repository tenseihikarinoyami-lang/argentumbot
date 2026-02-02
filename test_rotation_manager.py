"""
Test Suite para AssetRotationManager
Valida todos los comportamientos del sistema de rotación
"""

import sys
import io
import time
from datetime import datetime, timedelta

# Fix encoding issues on Windows
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from asset_rotation_manager import AssetRotationManager


def test_basic_operation_registration():
    """Test 1: Registrar una operación básica"""
    print("\n" + "="*70)
    print("TEST 1: Basic Operation Registration")
    print("="*70)
    
    manager = AssetRotationManager(max_operations_per_rotation=3, ml_confidence_threshold=0.65)
    
    # Intentar registrar operación con ML confidence bueno
    success = manager.register_operation(
        asset="EURUSD",
        operation_id="OP001",
        direction="CALL",
        entry_price=1.0850,
        ml_confidence=0.78,
        timeframe_minutes=5
    )
    
    assert success == True, "Failed to register operation with valid ML confidence"
    print("✅ Operation registered successfully")
    
    # Verificar que está en active operations
    active = manager.get_active_operations("EURUSD")
    assert len(active) == 1, "Operation not in active list"
    print(f"✅ Operation in active list: {len(active)} operation(s)")
    
    # Verificar que el activo está bloqueado
    locked = manager.get_locked_assets()
    assert "EURUSD" in locked, "Asset not locked"
    print("✅ Asset is locked")
    
    print("\n✅ TEST 1 PASSED")


def test_ml_threshold_enforcement():
    """Test 2: Rechazar operaciones con ML bajo"""
    print("\n" + "="*70)
    print("TEST 2: ML Threshold Enforcement")
    print("="*70)
    
    manager = AssetRotationManager(max_operations_per_rotation=3, ml_confidence_threshold=0.65)
    
    # Intentar con ML baja
    success = manager.register_operation(
        asset="GBPUSD",
        operation_id="OP002",
        direction="PUT",
        entry_price=1.2650,
        ml_confidence=0.55,  # BAJO
        timeframe_minutes=5
    )
    
    assert success == False, "Operation should be rejected with low ML confidence"
    print("✅ Operation rejected (ML confidence 55% < threshold 65%)")
    
    # Verificar que no está bloqueado
    locked = manager.get_locked_assets()
    assert "GBPUSD" not in locked, "Asset should not be locked"
    print("✅ Asset not locked")
    
    print("\n✅ TEST 2 PASSED")


def test_rotation_limit():
    """Test 3: Aplicar límite de 3 operaciones"""
    print("\n" + "="*70)
    print("TEST 3: Rotation Limit Enforcement (3 max)")
    print("="*70)
    
    manager = AssetRotationManager(max_operations_per_rotation=3, ml_confidence_threshold=0.65)
    
    # Registrar 3 operaciones
    for i in range(1, 4):
        success = manager.register_operation(
            asset="USDJPY",
            operation_id=f"OP{i:03d}",
            direction="CALL" if i % 2 == 0 else "PUT",
            entry_price=110.50 + i*0.01,
            ml_confidence=0.70 + i*0.01,
            timeframe_minutes=5
        )
        assert success == True, f"Failed to register operation {i}"
        print(f"✅ Operation {i}/3 registered")
    
    # Intentar registrar la 4ta
    success = manager.register_operation(
        asset="USDJPY",
        operation_id="OP004",
        direction="CALL",
        entry_price=110.53,
        ml_confidence=0.75,
        timeframe_minutes=5
    )
    
    assert success == False, "4th operation should be rejected"
    print("✅ 4th operation rejected (rotation limit 3/3)")
    
    # Verificar progreso
    progress = manager.get_rotation_progress("USDJPY")
    assert progress['rotation_complete'] == True, "Rotation should be marked complete"
    assert progress['remaining'] == 0, "No remaining operations"
    print(f"✅ Rotation complete: {progress['operations_count']}/{progress['max_operations']}")
    
    print("\n✅ TEST 3 PASSED")


def test_asset_locking():
    """Test 4: Bloqueo de activos durante operaciones activas"""
    print("\n" + "="*70)
    print("TEST 4: Asset Locking During Active Operations")
    print("="*70)
    
    manager = AssetRotationManager(max_operations_per_rotation=3, ml_confidence_threshold=0.65)
    
    # Registrar operación
    manager.register_operation(
        asset="EURUSD",
        operation_id="OP100",
        direction="CALL",
        entry_price=1.0850,
        ml_confidence=0.75,
        timeframe_minutes=5
    )
    
    # Intentar cambiar de activo
    can_switch, reason = manager.can_switch_asset("EURUSD", "GBPUSD")
    assert can_switch == False, "Should not allow switching with active operations"
    print(f"✅ Asset switch blocked: {reason}")
    
    # Cerrar operación
    manager.close_operation("EURUSD", "OP100", "win", 1.0860)
    print("✅ Operation closed")
    
    # Intentar cambiar de nuevo
    can_switch, reason = manager.can_switch_asset("EURUSD", "GBPUSD")
    assert can_switch == True, "Should allow switching after operations are closed"
    print(f"✅ Asset switch allowed: {reason}")
    
    print("\n✅ TEST 4 PASSED")


def test_operation_closure():
    """Test 5: Cierre de operación y desbloqueo"""
    print("\n" + "="*70)
    print("TEST 5: Operation Closure and Asset Unlocking")
    print("="*70)
    
    manager = AssetRotationManager(max_operations_per_rotation=3, ml_confidence_threshold=0.65)
    
    # Registrar 2 operaciones
    manager.register_operation("EURUSD", "OP200", "CALL", 1.0850, 0.75, 5)
    manager.register_operation("EURUSD", "OP201", "PUT", 1.0851, 0.72, 5)
    
    print("✅ 2 operations registered")
    
    locked = manager.get_locked_assets()
    assert "EURUSD" in locked, "Asset should be locked"
    print("✅ Asset locked (2 active operations)")
    
    # Cerrar primera operación
    manager.close_operation("EURUSD", "OP200", "loss", 1.0840)
    print("✅ Operation 1 closed")
    
    # Activo debe seguir bloqueado (tiene 1 operación activa)
    locked = manager.get_locked_assets()
    assert "EURUSD" in locked, "Asset should still be locked"
    print("✅ Asset still locked (1 active operation remaining)")
    
    # Cerrar segunda operación
    manager.close_operation("EURUSD", "OP201", "win", 1.0850)
    print("✅ Operation 2 closed")
    
    # Ahora debe estar desbloqueado
    locked = manager.get_locked_assets()
    assert "EURUSD" not in locked, "Asset should be unlocked"
    print("✅ Asset unlocked (no active operations)")
    
    print("\n✅ TEST 5 PASSED")


def test_multiple_assets():
    """Test 6: Manejo de múltiples activos simultáneamente"""
    print("\n" + "="*70)
    print("TEST 6: Multiple Assets Simultaneously")
    print("="*70)
    
    manager = AssetRotationManager(max_operations_per_rotation=3, ml_confidence_threshold=0.65)
    
    # Registrar operaciones en 3 activos
    assets = ["EURUSD", "GBPUSD", "USDJPY"]
    
    for i, asset in enumerate(assets):
        success = manager.register_operation(
            asset=asset,
            operation_id=f"{asset}_001",
            direction="CALL",
            entry_price=1.0 + i*0.01,
            ml_confidence=0.75,
            timeframe_minutes=5
        )
        assert success == True
        print(f"✅ Operation registered for {asset}")
    
    # Verificar que todos están bloqueados
    locked = manager.get_locked_assets()
    assert set(locked) == set(assets), "All assets should be locked"
    print(f"✅ All {len(assets)} assets locked: {', '.join(locked)}")
    
    # Cerrar una
    manager.close_operation("EURUSD", "EURUSD_001", "win", 1.0100)
    
    locked = manager.get_locked_assets()
    assert "EURUSD" not in locked, "EURUSD should be unlocked"
    assert set(locked) == {"GBPUSD", "USDJPY"}, "Others should still be locked"
    print(f"✅ EURUSD unlocked, others remain locked: {', '.join(locked)}")
    
    print("\n✅ TEST 6 PASSED")


    print("\n✅ TEST 6 PASSED")


def test_strict_duration_limit():
    """Test 6.5: Verificar limite estricto de 5 minutos aunque se completen las operaciones"""
    print("\n" + "="*70)
    print("TEST 6.5: Strict 5-Minute Duration Limit")
    print("="*70)
    
    manager = AssetRotationManager(max_operations_per_rotation=3, ml_confidence_threshold=0.65, min_rotation_duration_minutes=5)
    
    # 1. Registrar y cerrar 3 operaciones rápidamente (en 1 minuto)
    manager.register_operation("AUDCAD", "OP_FAST_1", "CALL", 0.9000, 0.75, 1)
    manager.close_operation("AUDCAD", "OP_FAST_1", "win", 0.9010)
    
    manager.register_operation("AUDCAD", "OP_FAST_2", "CALL", 0.9000, 0.75, 1)
    manager.close_operation("AUDCAD", "OP_FAST_2", "win", 0.9010)
    
    manager.register_operation("AUDCAD", "OP_FAST_3", "CALL", 0.9000, 0.75, 1)
    manager.close_operation("AUDCAD", "OP_FAST_3", "win", 0.9010)
    
    # Verificar que las operaciones estan completas
    progress = manager.get_rotation_progress("AUDCAD")
    assert progress['operations_count'] == 3, "Should have 3 operations"
    
    # 2. Intentar cambiar de activo INMEDIATAMENTE (no han pasado 5 mins, solo unos seguros)
    # Se asume que el tiempo real ha pasado muy poco desde la instanciación
    can_switch, reason = manager.can_switch_asset("AUDCAD", "EURUSD")
    
    # ESTO ES LO CRITICO: Debe fallar porque no han pasado 5 minutos
    assert can_switch == False, "Should NOT switch even if ops are done (must wait 5 mins)"
    assert "Strict 5min rule" in reason, f"Reason should mention strict rule, got: {reason}"
    print(f"✅ Strict 5min rule verified: {reason}")
    
    # 3. Simular que pasaron 5 minutos (hackeando start_time)
    start_time = datetime.now() - timedelta(minutes=6)
    manager.asset_rotation_state["AUDCAD"]['start_time'] = start_time
    
    can_switch, reason = manager.can_switch_asset("AUDCAD", "EURUSD")
    assert can_switch == True, "Should switch after time passed"
    print(f"✅ Switch allowed after time passed: {reason}")
    
    print("\n✅ TEST 6.5 PASSED")


def test_rotation_reset():
    """Test 7: Reset de ciclo de rotación"""
    print("\n" + "="*70)
    print("TEST 7: Rotation Cycle Reset")
    print("="*70)
    
    manager = AssetRotationManager(max_operations_per_rotation=3, ml_confidence_threshold=0.65)
    
    # Completar rotación
    for i in range(1, 4):
        manager.register_operation(
            asset="EURUSD",
            operation_id=f"OP{i:03d}",
            direction="CALL",
            entry_price=1.0850,
            ml_confidence=0.75,
            timeframe_minutes=5
        )
    
    progress = manager.get_rotation_progress("EURUSD")
    assert progress['rotation_complete'] == True
    print(f"✅ Rotation complete: {progress['operations_count']}/3")
    
    # Cerrar todas las operaciones
    for i in range(1, 4):
        manager.close_operation("EURUSD", f"OP{i:03d}", "win", 1.0860)
    
    print("✅ All operations closed")
    
    # Reset
    manager.reset_asset_rotation("EURUSD")
    progress = manager.get_rotation_progress("EURUSD")
    
    assert progress['rotation_complete'] == False
    assert progress['operations_count'] == 0
    assert progress['remaining'] == 3
    print(f"✅ Rotation reset: {progress['operations_count']}/3")
    
    # Puede registrar de nuevo
    success = manager.register_operation(
        asset="EURUSD",
        operation_id="OP_NEW",
        direction="CALL",
        entry_price=1.0850,
        ml_confidence=0.75,
        timeframe_minutes=5
    )
    assert success == True
    print("✅ Can register new operations after reset")
    
    print("\n✅ TEST 7 PASSED")


def test_status_report():
    """Test 8: Reporte de estado"""
    print("\n" + "="*70)
    print("TEST 8: Status Report")
    print("="*70)
    
    manager = AssetRotationManager(max_operations_per_rotation=3, ml_confidence_threshold=0.65)
    
    manager.register_operation("EURUSD", "OP001", "CALL", 1.0850, 0.75, 5)
    manager.register_operation("GBPUSD", "OP002", "PUT", 1.2650, 0.72, 5)
    
    report = manager.get_status_report()
    
    assert "EURUSD" in report, "EURUSD should be in report"
    assert "GBPUSD" in report, "GBPUSD should be in report"
    assert "Status Report" in report, "Should have header"
    
    print("✅ Status report generated:")
    print(report)
    
    print("\n✅ TEST 8 PASSED")


def run_all_tests():
    """Ejecutar todos los tests"""
    print("\n" + "="*70)
    print("ASSET ROTATION MANAGER - COMPREHENSIVE TEST SUITE")
    print("="*70)
    
    tests = [
        test_basic_operation_registration,
        test_ml_threshold_enforcement,
        test_rotation_limit,
        test_asset_locking,
        test_operation_closure,
        test_multiple_assets,
        test_strict_duration_limit,
        test_rotation_reset,
        test_status_report,
    ]
    
    passed = 0
    failed = 0
    
    for test_func in tests:
        try:
            test_func()
            passed += 1
        except AssertionError as e:
            print(f"\n❌ TEST FAILED: {e}")
            failed += 1
        except Exception as e:
            print(f"\n❌ TEST ERROR: {e}")
            failed += 1
    
    print("\n" + "="*70)
    print(f"TEST RESULTS: {passed} passed, {failed} failed")
    print("="*70)
    
    if failed == 0:
        print("\n✅ ALL TESTS PASSED!")
    else:
        print(f"\n❌ {failed} TESTS FAILED")
    
    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)
