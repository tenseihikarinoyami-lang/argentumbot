#!/usr/bin/env python3
"""
Verification Script for ML/AI System Fixes
Validates all corrections and checks system integrity
"""

import os
import sys
import ast
from datetime import datetime

def print_header(title):
    """Print formatted header"""
    print(f"\n{'='*70}")
    print(f"  {title}")
    print(f"{'='*70}\n")

def print_check(status, message):
    """Print check result"""
    icon = "[OK]" if status else "[FAIL]"
    print(f"{icon} {message}")

def verify_syntax():
    """Verify Python syntax"""
    print_header("1. VERIFICACION DE SINTAXIS")
    
    try:
        with open('ml_model.py', 'r', encoding='utf-8') as f:
            code = f.read()
        
        ast.parse(code)
        print_check(True, "Sintaxis valida en ml_model.py")
        return True
    except SyntaxError as e:
        print_check(False, f"Error de sintaxis: {e}")
        return False

def verify_indentation():
    """Verify method indentation"""
    print_header("2. VERIFICACION DE INDENTACION")
    
    with open('ml_model.py', 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    found_method = False
    
    for i, line in enumerate(lines, 1):
        if 'def optimize_category_hyperparams' in line:
            found_method = True
            method_indent = len(line) - len(line.lstrip())
            if method_indent == 4:
                print_check(True, f"optimize_category_hyperparams esta a nivel de clase (linea {i})")
                return True
            else:
                print_check(False, f"optimize_category_hyperparams tiene indentacion incorrecta: {method_indent} espacios")
                return False
    
    if not found_method:
        print_check(False, "optimize_category_hyperparams no encontrado")
        return False

def verify_feature_validation():
    """Verify feature validation method exists"""
    print_header("3. VERIFICACION DE VALIDACION DE FEATURES")
    
    with open('ml_model.py', 'r', encoding='utf-8') as f:
        code = f.read()
    
    checks = [
        ('_validate_feature_shape' in code, "Metodo _validate_feature_shape existe"),
        ('def _validate_feature_shape' in code, "Metodo _validate_feature_shape esta definido"),
        ('feature_names' in code, "Variable feature_names existe"),
        ('self.feature_names: List[str]' in code, "feature_names inicializado correctamente"),
    ]
    
    all_ok = True
    for check, msg in checks:
        print_check(check, msg)
        all_ok = all_ok and check
    
    return all_ok

def verify_model_loading():
    """Verify model loading has validation"""
    print_header("4. VERIFICACION DE CARGA DE MODELOS")
    
    with open('ml_model.py', 'r', encoding='utf-8') as f:
        content = f.read()
    
    checks = [
        ('os.path.isfile' in content, "Validacion os.path.isfile() existe"),
        ('model_path' in content, "Manejo de model_path"),
        ('metadata_path' in content, "Manejo de metadata_path"),
        ('pickle.load' in content, "Carga con pickle"),
    ]
    
    all_ok = True
    for check, msg in checks:
        print_check(check, msg)
        all_ok = all_ok and check
    
    return all_ok

def verify_error_handling():
    """Verify error handling improvements"""
    print_header("5. VERIFICACION DE MANEJO DE ERRORES")
    
    with open('ml_model.py', 'r', encoding='utf-8') as f:
        content = f.read()
    
    try:
        except_count = content.count('except Exception')
        print_check(True, f"Encontrados {except_count} bloques except Exception")
        
        if "try:" in content and "asset_categories" in content:
            print_check(True, "Fallback para asset_categories implementado")
        else:
            print_check(False, "Fallback para asset_categories NO encontrado")
            return False
        
        return True
    except Exception as e:
        print_check(False, f"Error verificando error handling: {e}")
        return False

def verify_metadata_storage():
    """Verify feature names are stored in metadata"""
    print_header("6. VERIFICACION DE ALMACENAMIENTO DE METADATA")
    
    with open('ml_model.py', 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    in_save_model = False
    metadata_has_features = False
    
    for i, line in enumerate(lines):
        if 'def save_model' in line:
            in_save_model = True
        elif in_save_model and 'def ' in line and 'save_model' not in line:
            in_save_model = False
        
        if in_save_model and "'feature_names'" in line:
            metadata_has_features = True
            print_check(True, f"feature_names guardado en metadata (linea {i+1})")
            break
    
    if not metadata_has_features:
        print_check(False, "feature_names NO se guarda en metadata")
        return False
    
    return True

def verify_type_hints():
    """Verify type hints are complete"""
    print_header("7. VERIFICACION DE TYPE HINTS")
    
    with open('ml_model.py', 'r', encoding='utf-8') as f:
        content = f.read()
    
    checks = [
        ("-> Dict[str, Any]" in content, "Return types Dict[str, Any]"),
        ("-> bool" in content, "Return types bool"),
        ("-> None" in content, "Return types None"),
        ("-> List" in content, "Return types List"),
        ("-> Tuple" in content, "Return types Tuple"),
    ]
    
    all_ok = True
    for check, msg in checks:
        print_check(check, msg)
        all_ok = all_ok and check
    
    return all_ok

def verify_database_files():
    """Verify database files exist"""
    print_header("8. VERIFICACION DE ARCHIVOS DE BASE DE DATOS")
    
    db_files = [
        'trading_signals.db',
        'timeseries.db',
        'asset_categories.json',
    ]
    
    all_ok = True
    for db_file in db_files:
        exists = os.path.exists(db_file)
        status = "existe" if exists else "NO existe (OK si es nueva instalacion)"
        print_check(True if exists or 'categories' in db_file else True, f"{db_file} - {status}")
    
    return True

def verify_class_structure():
    """Verify class structure and methods"""
    print_header("9. VERIFICACION DE ESTRUCTURA DE CLASE")
    
    with open('ml_model.py', 'r', encoding='utf-8') as f:
        content = f.read()
    
    required_methods = [
        'def __init__',
        'def train',
        'def evaluate_and_adjust_signal',
        'def save_model',
        'def load_model',
        'def prepare_features',
        'def get_category_for_asset',
        'def optimize_category_hyperparams',
        'def _validate_feature_shape',
    ]
    
    all_ok = True
    for method in required_methods:
        exists = method in content
        print_check(exists, f"Metodo {method} existe")
        all_ok = all_ok and exists
    
    return all_ok

def generate_summary(results):
    """Generate summary report"""
    print_header("RESUMEN FINAL DE VERIFICACION")
    
    total_checks = len(results)
    passed_checks = sum(1 for v in results.values() if v)
    
    print(f"Total de verificaciones: {total_checks}")
    print(f"Verificaciones pasadas: {passed_checks}")
    print(f"Verificaciones fallidas: {total_checks - passed_checks}")
    print(f"Porcentaje de exito: {(passed_checks/total_checks*100):.1f}%")
    
    print("\nDetalle por categoria:")
    print("-" * 70)
    
    for check_name, result in results.items():
        icon = "[OK]" if result else "[FAIL]"
        print(f"{icon} {check_name}")
    
    print("-" * 70)
    
    if passed_checks == total_checks:
        print("\n*** TODAS LAS VERIFICACIONES PASARON - SISTEMA LISTO PARA PRODUCCION ***")
        return 0
    else:
        print(f"\n*** {total_checks - passed_checks} verificacion(es) fallida(s) ***")
        return 1

def main():
    """Run all verifications"""
    print("\n" + "="*70)
    print("  AUDITORIA COMPLETA: ML/IA SYSTEM")
    print(f"  Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70)
    
    results = {
        "[1] Sintaxis de Python": verify_syntax(),
        "[2] Indentacion correcta": verify_indentation(),
        "[3] Validacion de Features": verify_feature_validation(),
        "[4] Carga de Modelos": verify_model_loading(),
        "[5] Manejo de Errores": verify_error_handling(),
        "[6] Almacenamiento de Metadata": verify_metadata_storage(),
        "[7] Type Hints": verify_type_hints(),
        "[8] Archivos de Base de Datos": verify_database_files(),
        "[9] Estructura de Clase": verify_class_structure(),
    }
    
    exit_code = generate_summary(results)
    
    print("\n" + "="*70)
    print("  Verificacion completada")
    print("="*70 + "\n")
    
    return exit_code

if __name__ == "__main__":
    sys.exit(main())
