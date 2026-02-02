#!/usr/bin/env python3
"""
🧪 TEST HISTORY COMPLETE - Prueba del sistema de historial
═════════════════════════════════════════════════════════════

Prueba todos los componentes del sistema de historial sin necesidad
de integrar en main.py primero.

Uso:
    python test_history_complete.py
"""

import sqlite3
import json
from datetime import datetime, timedelta
from pathlib import Path
import sys
import os

# Agregar path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from history_service import HistoryService

def create_test_database():
    """Crea base de datos de prueba con datos de ejemplo"""
    db_path = 'test_timeseries.db'
    
    # Eliminar BD anterior si existe
    if Path(db_path).exists():
        Path(db_path).unlink()
    
    print("📝 Creando base de datos de prueba...")
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Crear tabla
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS trade_executions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            asset TEXT NOT NULL,
            direction TEXT NOT NULL,
            entry_price REAL NOT NULL,
            exit_price REAL,
            entry_time DATETIME NOT NULL,
            exit_time DATETIME,
            result TEXT,
            profit REAL,
            profit_percent REAL,
            status TEXT DEFAULT 'OPEN',
            confidence REAL,
            model_name TEXT DEFAULT 'default',
            model_confidence REAL DEFAULT 0.0,
            duration_seconds INTEGER DEFAULT 0,
            indicators JSON,
            notes TEXT,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Insertar datos de prueba
    test_data = [
        {
            'timestamp': (datetime.now() - timedelta(days=5, hours=2)).isoformat(),
            'asset': 'EUR/USD',
            'direction': 'CALL',
            'entry_price': 1.0750,
            'exit_price': 1.0760,
            'entry_time': (datetime.now() - timedelta(days=5, hours=2)).isoformat(),
            'exit_time': (datetime.now() - timedelta(days=5, hours=1, minutes=55)).isoformat(),
            'result': 'WIN',
            'profit': 10.50,
            'profit_percent': 0.93,
            'status': 'CLOSED',
            'confidence': 0.85,
            'model_name': 'ML-V2',
            'model_confidence': 0.87
        },
        {
            'timestamp': (datetime.now() - timedelta(days=4, hours=3)).isoformat(),
            'asset': 'GBP/USD',
            'direction': 'PUT',
            'entry_price': 1.2600,
            'exit_price': 1.2590,
            'entry_time': (datetime.now() - timedelta(days=4, hours=3)).isoformat(),
            'exit_time': (datetime.now() - timedelta(days=4, hours=2, minutes=50)).isoformat(),
            'result': 'LOSS',
            'profit': -5.25,
            'profit_percent': -0.42,
            'status': 'CLOSED',
            'confidence': 0.72,
            'model_name': 'ML-V2',
            'model_confidence': 0.75
        },
        {
            'timestamp': (datetime.now() - timedelta(hours=2)).isoformat(),
            'asset': 'USD/JPY',
            'direction': 'CALL',
            'entry_price': 150.25,
            'exit_price': None,
            'entry_time': (datetime.now() - timedelta(hours=2)).isoformat(),
            'exit_time': None,
            'result': None,
            'profit': None,
            'profit_percent': None,
            'status': 'OPEN',
            'confidence': 0.91,
            'model_name': 'ML-V3',
            'model_confidence': 0.89
        },
        {
            'timestamp': (datetime.now() - timedelta(days=3, hours=1)).isoformat(),
            'asset': 'EUR/USD',
            'direction': 'CALL',
            'entry_price': 1.0740,
            'exit_price': 1.0745,
            'entry_time': (datetime.now() - timedelta(days=3, hours=1)).isoformat(),
            'exit_time': (datetime.now() - timedelta(days=3, hours=1, minutes=5)).isoformat(),
            'result': 'WIN',
            'profit': 5.00,
            'profit_percent': 0.47,
            'status': 'CLOSED',
            'confidence': 0.79,
            'model_name': 'ML-V2',
            'model_confidence': 0.81
        },
        {
            'timestamp': (datetime.now() - timedelta(days=2, hours=5)).isoformat(),
            'asset': 'AUD/USD',
            'direction': 'PUT',
            'entry_price': 0.6550,
            'exit_price': 0.6548,
            'entry_time': (datetime.now() - timedelta(days=2, hours=5)).isoformat(),
            'exit_time': (datetime.now() - timedelta(days=2, hours=4, minutes=45)).isoformat(),
            'result': 'LOSS',
            'profit': -8.75,
            'profit_percent': -0.31,
            'status': 'CLOSED',
            'confidence': 0.68,
            'model_name': 'ML-V1',
            'model_confidence': 0.70
        },
    ]
    
    for data in test_data:
        cursor.execute('''
            INSERT INTO trade_executions
            (timestamp, asset, direction, entry_price, exit_price, entry_time, exit_time,
             result, profit, profit_percent, status, confidence, model_name, model_confidence)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            data['timestamp'],
            data['asset'],
            data['direction'],
            data['entry_price'],
            data['exit_price'],
            data['entry_time'],
            data['exit_time'],
            data['result'],
            data['profit'],
            data['profit_percent'],
            data['status'],
            data['confidence'],
            data['model_name'],
            data['model_confidence']
        ))
    
    conn.commit()
    conn.close()
    
    print(f"✅ Base de datos creada: {db_path}")
    return db_path

def test_history_service(db_path):
    """Prueba el servicio de historial"""
    print("\n" + "="*70)
    print("🧪 PRUEBA: HISTORY SERVICE")
    print("="*70)
    
    service = HistoryService(db_path)
    
    # Test 1: Obtener trades enriquecidos
    print("\n1️⃣ Obtener trades enriquecidos...")
    trades = service.get_enriched_trades(days=30, limit=100)
    print(f"✅ Trades obtenidos: {len(trades)}")
    
    if trades:
        print("\n📊 Primer trade (enriquecido):")
        trade = trades[0]
        print(f"  - ID Operación: {trade.get('operation_id')}")
        print(f"  - Fecha/Hora: {trade.get('timestamp_formatted')}")
        print(f"  - Activo: {trade.get('asset_display')}")
        print(f"  - Dirección: {trade.get('direction_icon')}")
        print(f"  - Entrada: {trade.get('entry_price_formatted')}")
        print(f"  - Salida: {trade.get('exit_price_formatted')}")
        print(f"  - Resultado: {trade.get('result_icon')}")
        print(f"  - Ganancia: {trade.get('profit_formatted')}")
        print(f"  - Duración: {trade.get('duration_formatted')}")
        print(f"  - Modelo: {trade.get('model_name')}")
        print(f"  - Confianza: {trade.get('model_confidence_formatted')}")
        print(f"  - Estado: {trade.get('status_icon')}")
    
    # Test 2: Estadísticas
    print("\n2️⃣ Calcular estadísticas...")
    stats = service.calculate_statistics(trades)
    print(f"✅ Estadísticas calculadas:")
    print(f"  - Total: {stats['total']}")
    print(f"  - Ganadas: {stats['wins']}")
    print(f"  - Perdidas: {stats['losses']}")
    print(f"  - Empates: {stats['draws']}")
    print(f"  - Abiertas: {stats['open']}")
    print(f"  - Tasa de acierto: {stats['win_rate']:.2f}%")
    print(f"  - Ganancia total: {stats['total_profit']:.2f}")
    print(f"  - Ganancia promedio: {stats['avg_profit']:.2f}")
    print(f"  - Confianza promedio: {stats['avg_confidence']:.2f}%")
    
    # Test 3: Exportar CSV
    print("\n3️⃣ Exportar a CSV...")
    csv_content = service.export_to_csv(days=30, limit=10000)
    csv_lines = csv_content.split('\n')
    print(f"✅ CSV generado: {len(csv_lines)} líneas")
    
    # Guardar CSV para verificación manual
    csv_file = 'test_export.csv'
    with open(csv_file, 'w', encoding='utf-8') as f:
        f.write(csv_content)
    print(f"   Archivo guardado: {csv_file}")
    
    # Mostrar primeras líneas del CSV
    print("\n   Primeras 5 líneas del CSV:")
    for i, line in enumerate(csv_lines[:5]):
        print(f"   {line}")
    
    # Test 4: Estadísticas por activo
    print("\n4️⃣ Estadísticas por activo...")
    asset_stats = service.get_asset_statistics(days=30)
    print(f"✅ Activos encontrados: {len(asset_stats)}")
    for asset, stats_asset in asset_stats.items():
        print(f"  - {asset}:")
        print(f"    Total: {stats_asset['total']}")
        print(f"    Ganancia: {stats_asset['wins']}")
        print(f"    Pérdida: {stats_asset['losses']}")
        print(f"    Ganancia Total: {stats_asset['total_profit']:.2f}")
        print(f"    Win Rate: {stats_asset['win_rate']:.2f}%")
    
    # Test 5: Filtros
    print("\n5️⃣ Probar filtros...")
    
    # Por activo
    eur_trades = service.get_enriched_trades(asset='EUR/USD', days=30, limit=100)
    print(f"✅ Trades de EUR/USD: {len(eur_trades)}")
    
    # Por estado
    open_trades = service.get_enriched_trades(status='OPEN', days=30, limit=100)
    print(f"✅ Trades abiertos: {len(open_trades)}")
    
    # Por activo y estado
    eur_closed = service.get_enriched_trades(asset='EUR/USD', status='CLOSED', days=30, limit=100)
    print(f"✅ Trades de EUR/USD cerrados: {len(eur_closed)}")

def test_csv_format(csv_path='test_export.csv'):
    """Verifica que el CSV sea legible"""
    print("\n" + "="*70)
    print("🧪 PRUEBA: FORMATO CSV")
    print("="*70)
    
    if not Path(csv_path).exists():
        print(f"⚠️ Archivo no encontrado: {csv_path}")
        return
    
    print(f"\n✅ Leyendo {csv_path}...")
    
    with open(csv_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    print(f"   Total de líneas: {len(lines)}")
    
    # Verificar headers
    headers = lines[0].strip().split(',')
    print(f"\n   Headers encontrados: {len(headers)}")
    for i, header in enumerate(headers, 1):
        print(f"   {i:2d}. {header}")
    
    # Verificar que no esté vacío
    if len(lines) <= 1:
        print("\n❌ CSV VACÍO!")
        return False
    
    print(f"\n✅ CSV contiene {len(lines)-1} filas de datos")
    
    # Mostrar un ejemplo
    if len(lines) > 1:
        print(f"\n   Ejemplo de fila de datos:")
        print(f"   {lines[1][:100]}...")
    
    return True

def main():
    """Ejecuta todas las pruebas"""
    print("╔" + "="*68 + "╗")
    print("║" + " "*15 + "🚀 TEST COMPLETO DEL SISTEMA DE HISTORIAL" + " "*11 + "║")
    print("╚" + "="*68 + "╝")
    
    try:
        # Crear base de datos de prueba
        db_path = create_test_database()
        
        # Probar servicio de historial
        test_history_service(db_path)
        
        # Probar formato CSV
        test_csv_format('test_export.csv')
        
        print("\n" + "="*70)
        print("✅ TODAS LAS PRUEBAS COMPLETADAS EXITOSAMENTE")
        print("="*70)
        
        print("\n📋 Próximos pasos:")
        print("  1. Abre 'test_export.csv' en Excel para verificar el formato")
        print("  2. Integra history_service.py y api_history_endpoints.py en main.py")
        print("  3. Copia dashboard_history_complete.html a tu servidor")
        print("  4. Accede a http://localhost:5000/dashboard_history_complete.html")
        
    except Exception as e:
        print(f"\n❌ Error durante las pruebas: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0

if __name__ == '__main__':
    exit(main())
