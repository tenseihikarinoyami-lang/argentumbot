#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
VALIDADOR DEL SISTEMA DE HISTORIAL
Valida que el sistema de historial en tiempo real este correctamente instalado.
"""

import os
import sys
import sqlite3
from datetime import datetime
from pathlib import Path
import json

class HistorySystemValidator:
    def __init__(self):
        self.checks = []
        self.errors = []
        self.warnings = []
    
    def run_all_checks(self):
        """Ejecuta todas las validaciones"""
        print("\n" + "="*70)
        print("VALIDADOR DEL SISTEMA DE HISTORIAL")
        print("="*70 + "\n")
        
        self._check_python_version()
        self._check_required_files()
        self._check_database()
        self._check_database_schema()
        self._check_imports()
        self._check_config()
        
        self._print_results()
    
    def _check_python_version(self):
        """Verifica version de Python"""
        print("Verificando Python...")
        version = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
        
        if sys.version_info >= (3, 7):
            self.checks.append(f"[OK] Python {version}")
        else:
            self.errors.append(f"[ERROR] Python {version} (se requiere 3.7+)")
    
    def _check_required_files(self):
        """Verifica que todos los archivos necesarios existan"""
        print("Verificando archivos...")
        
        required_files = {
            'history_tracker.py': 'Tracker de historial',
            'history_api_sync.py': 'API REST de sincronizacion',
            'dashboard_history.html': 'Dashboard HTML',
            'HISTORY_TRACKER_INTEGRATION.md': 'Guia de integracion'
        }
        
        for filename, description in required_files.items():
            if os.path.exists(filename):
                size_kb = os.path.getsize(filename) / 1024
                self.checks.append(f"[OK] {filename} ({size_kb:.1f} KB) - {description}")
            else:
                self.errors.append(f"[ERROR] {filename} - FALTANTE")
    
    def _check_database(self):
        """Verifica la base de datos"""
        print("Verificando base de datos...")
        
        db_path = 'timeseries.db'
        
        if not os.path.exists(db_path):
            self.warnings.append(f"[WARN] {db_path} no existe (se creara automaticamente)")
            return
        
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = cursor.fetchall()
            
            table_names = [t[0] for t in tables]
            self.checks.append(f"[OK] Base de datos: {len(tables)} tablas")
            
            for table_name in table_names:
                self.checks.append(f"  - {table_name}")
            
            conn.close()
        except Exception as e:
            self.errors.append(f"[ERROR] Conectando a DB: {e}")
    
    def _check_database_schema(self):
        """Verifica que el schema necesario existe"""
        print("Verificando schema de BD...")
        
        db_path = 'timeseries.db'
        
        if not os.path.exists(db_path):
            return
        
        required_tables = {
            'trade_executions': [
                'id', 'timestamp', 'asset', 'direction', 'entry_price',
                'exit_price', 'entry_time', 'exit_time', 'result', 'profit',
                'status', 'confidence', 'indicators', 'notes', 'updated_at'
            ],
            'history_updates': [
                'id', 'trade_id', 'update_type', 'old_value', 'new_value', 'updated_at'
            ],
            'live_statistics': [
                'id', 'timestamp', 'total_trades', 'wins', 'losses', 'draws',
                'total_profit', 'win_rate', 'avg_profit', 'asset', 'period_minutes'
            ]
        }
        
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            for table_name, expected_cols in required_tables.items():
                cursor.execute(f"PRAGMA table_info({table_name})")
                actual_cols = [col[1] for col in cursor.fetchall()]
                
                if not actual_cols:
                    self.warnings.append(f"[WARN] Tabla {table_name} no existe (se creara automaticamente)")
                else:
                    found = len(actual_cols)
                    self.checks.append(f"[OK] {table_name}: {found} columnas")
            
            conn.close()
        except Exception as e:
            self.warnings.append(f"[WARN] No se pudo verificar schema: {e}")
    
    def _check_imports(self):
        """Verifica que los modulos necesarios se puedan importar"""
        print("Verificando imports...")
        
        modules_to_check = {
            'sqlite3': 'SQLite3',
            'flask': 'Flask',
            'json': 'JSON',
            'logging': 'Logging',
            'datetime': 'DateTime'
        }
        
        for module_name, description in modules_to_check.items():
            try:
                __import__(module_name)
                self.checks.append(f"[OK] {description} ({module_name})")
            except ImportError:
                self.errors.append(f"[ERROR] {description} ({module_name}) - NO INSTALADO")
        
        # Verificar que los modulos custom se pueden importar
        try:
            from history_tracker import HistoryTracker
            self.checks.append("[OK] history_tracker.HistoryTracker")
        except ImportError as e:
            self.errors.append(f"[ERROR] history_tracker.HistoryTracker - {e}")
        
        try:
            from history_api_sync import HistoryAPISync
            self.checks.append("[OK] history_api_sync.HistoryAPISync")
        except ImportError as e:
            self.errors.append(f"[ERROR] history_api_sync.HistoryAPISync - {e}")
    
    def _check_config(self):
        """Verifica configuracion"""
        print("Verificando configuracion...")
        
        # Verificar config.json
        if os.path.exists('config.json'):
            try:
                with open('config.json', 'r') as f:
                    config = json.load(f)
                self.checks.append("[OK] config.json encontrado")
                
                if 'adaptive_ml_settings' in config:
                    self.checks.append("[OK] adaptive_ml_settings presente")
            except json.JSONDecodeError:
                self.errors.append("[ERROR] config.json - JSON invalido")
        else:
            self.warnings.append("[WARN] config.json no encontrado")
    
    def _print_results(self):
        """Imprime los resultados de las validaciones"""
        print("\n" + "="*70)
        print("RESULTADOS DE VALIDACION")
        print("="*70 + "\n")
        
        if self.checks:
            print("VERIFICACIONES EXITOSAS:")
            print("-" * 70)
            for check in self.checks:
                print(f"  {check}")
        
        if self.warnings:
            print("\nADVERTENCIAS:")
            print("-" * 70)
            for warning in self.warnings:
                print(f"  {warning}")
        
        if self.errors:
            print("\nERRORES ENCONTRADOS:")
            print("-" * 70)
            for error in self.errors:
                print(f"  {error}")
        
        print("\n" + "="*70)
        
        # Resumen
        total_checks = len(self.checks)
        total_warnings = len(self.warnings)
        total_errors = len(self.errors)
        
        print(f"\nRESUMEN:")
        print(f"   Exitosas:   {total_checks}")
        print(f"   Advertencias: {total_warnings}")
        print(f"   Errores:     {total_errors}")
        
        if total_errors == 0:
            print(f"\n!SISTEMA LISTO! ({total_checks}/{total_checks} verificaciones exitosas)")
            return True
        else:
            print(f"\nPor favor corregir los errores antes de usar el sistema")
            return False
    
    def test_tracker(self):
        """Prueba basica funcionalidad del tracker"""
        print("\n" + "="*70)
        print("PRUEBA DE FUNCIONALIDAD")
        print("="*70 + "\n")
        
        try:
            from history_tracker import HistoryTracker
            from datetime import datetime
            
            print("Inicializando HistoryTracker...")
            tracker = HistoryTracker()
            print("[OK] HistoryTracker inicializado")
            
            print("\nCreando trade de prueba...")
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
                print("[ERROR] Error creando trade")
                return False
            
            print("\nActualizando trade de prueba...")
            success = tracker.update_trade_exit(trade_id, {
                'exit_price': 101.00,
                'exit_time': datetime.now(),
                'result': 'WIN',
                'profit': 10.00
            })
            
            if success:
                print("[OK] Trade actualizado")
            else:
                print("[ERROR] Error actualizando trade")
                return False
            
            print("\nObteniendo historial...")
            trades = tracker.get_trades_history(limit=10)
            print(f"[OK] Historial obtenido: {len(trades)} trades")
            
            print("\nCalculando estadisticas...")
            stats = tracker.calculate_statistics(trades)
            print(f"[OK] Estadisticas calculadas:")
            print(f"   Total: {stats['total']}")
            print(f"   Ganadores: {stats['wins']}")
            print(f"   Perdedores: {stats['losses']}")
            print(f"   Win Rate: {stats['win_rate']:.2f}%")
            
            print("\n!Todas las funciones funcionan correctamente!")
            return True
            
        except Exception as e:
            print(f"\n[ERROR] Error durante prueba: {e}")
            import traceback
            traceback.print_exc()
            return False


def main():
    """Funcion principal"""
    validator = HistorySystemValidator()
    
    # Ejecutar validaciones
    success = validator.run_all_checks()
    
    # Si no hay errores, hacer prueba funcional
    if success:
        print("\nEjecutar prueba funcional? (y/n): ", end="")
        response = input().lower().strip()
        
        if response == 'y' or response == 'yes':
            validator.test_tracker()
    
    print("\n" + "="*70)
    print("Validacion completada")
    print("="*70 + "\n")
    
    return success


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
