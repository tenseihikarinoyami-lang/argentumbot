"""
DIAGNÓSTICO COMPLETO - DASHBOARD Y HISTORIAL DE SEÑALES
Verifica:
1. Si el servidor Flask está corriendo
2. La integridad de la base de datos
3. Si se están registrando las señales
4. Si se están registrando los resultados
"""

import sqlite3
import json
from pathlib import Path
from datetime import datetime, timedelta

def diagnose_databases():
    """Diagnosticar ambas bases de datos"""
    
    print("=" * 80)
    print("🔍 DIAGNÓSTICO - SISTEMA DE HISTORIAL Y SEÑALES")
    print("=" * 80)
    
    # 1. Verificar trading_signals.db
    print("\n📊 BASE DE DATOS 1: trading_signals.db")
    print("-" * 80)
    
    trading_db = Path('trading_signals.db')
    if not trading_db.exists():
        print("❌ trading_signals.db NO EXISTE")
    else:
        print(f"✅ trading_signals.db existe (tamaño: {trading_db.stat().st_size / 1024:.1f} KB)")
        
        try:
            conn = sqlite3.connect('trading_signals.db')
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Verificar tabla signals
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = cursor.fetchall()
            print(f"\n   Tablas encontradas: {len(tables)}")
            for table in tables:
                cursor.execute(f"SELECT COUNT(*) FROM {table[0]}")
                count = cursor.fetchone()[0]
                print(f"      - {table[0]}: {count} registros")
            
            # Detalles de tabla signals
            print("\n   📋 Últimas 5 SEÑALES:")
            cursor.execute("""
                SELECT id, asset, direction, timestamp, confidence, result 
                FROM signals 
                ORDER BY timestamp DESC 
                LIMIT 5
            """)
            signals = cursor.fetchall()
            if signals:
                for sig in signals:
                    result_str = sig['result'] if sig['result'] else "PENDING"
                    print(f"      ID={sig['id']}: {sig['asset']} {sig['direction']} "
                          f"({sig['timestamp']}) | Conf={sig['confidence']:.2f} | Result={result_str}")
            else:
                print("      ⚠️  NO HAY SEÑALES")
            
            # Estadísticas de tabla signals
            cursor.execute("""
                SELECT 
                    COUNT(*) as total,
                    SUM(CASE WHEN result='win' THEN 1 ELSE 0 END) as wins,
                    SUM(CASE WHEN result='loss' THEN 1 ELSE 0 END) as losses,
                    SUM(CASE WHEN result IS NULL THEN 1 ELSE 0 END) as pending
                FROM signals
            """)
            stats = cursor.fetchone()
            print(f"\n   📈 ESTADÍSTICAS:")
            print(f"      Total: {stats['total']}")
            print(f"      Ganancias: {stats['wins']}")
            print(f"      Pérdidas: {stats['losses']}")
            print(f"      Pendientes: {stats['pending']}")
            
            if stats['total'] > 0:
                win_rate = (stats['wins'] / stats['total'] * 100) if stats['wins'] else 0
                print(f"      Win Rate: {win_rate:.1f}%")
            
            conn.close()
            
        except Exception as e:
            print(f"❌ Error leyendo trading_signals.db: {e}")
    
    # 2. Verificar timeseries.db
    print("\n\n📊 BASE DE DATOS 2: timeseries.db")
    print("-" * 80)
    
    ts_db = Path('timeseries.db')
    if not ts_db.exists():
        print("❌ timeseries.db NO EXISTE")
    else:
        print(f"✅ timeseries.db existe (tamaño: {ts_db.stat().st_size / 1024:.1f} KB)")
        
        try:
            conn = sqlite3.connect('timeseries.db')
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Verificar tablas
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = cursor.fetchall()
            print(f"\n   Tablas encontradas: {len(tables)}")
            for table in tables:
                cursor.execute(f"SELECT COUNT(*) FROM {table[0]}")
                count = cursor.fetchone()[0]
                print(f"      - {table[0]}: {count} registros")
            
            # Detalles de trade_executions
            print("\n   🏦 Últimas 5 EJECUCIONES DE TRADES:")
            cursor.execute("""
                SELECT id, asset, direction, entry_price, exit_price, result, status 
                FROM trade_executions 
                ORDER BY timestamp DESC 
                LIMIT 5
            """)
            trades = cursor.fetchall()
            if trades:
                for trade in trades:
                    print(f"      ID={trade['id']}: {trade['asset']} {trade['direction']} "
                          f"Entry={trade['entry_price']} Exit={trade['exit_price'] or 'N/A'} "
                          f"Result={trade['result'] or 'OPEN'} Status={trade['status']}")
            else:
                print("      ⚠️  NO HAY TRADES EJECUTADOS")
            
            # Estadísticas
            cursor.execute("""
                SELECT 
                    COUNT(*) as total,
                    SUM(CASE WHEN result='WIN' THEN 1 ELSE 0 END) as wins,
                    SUM(CASE WHEN result='LOSS' THEN 1 ELSE 0 END) as losses,
                    SUM(CASE WHEN status='OPEN' THEN 1 ELSE 0 END) as open_trades
                FROM trade_executions
            """)
            stats = cursor.fetchone()
            print(f"\n   📈 ESTADÍSTICAS:")
            print(f"      Total de trades: {stats['total']}")
            print(f"      Ganadores: {stats['wins']}")
            print(f"      Perdedores: {stats['losses']}")
            print(f"      Abiertos: {stats['open_trades']}")
            
            conn.close()
            
        except Exception as e:
            print(f"❌ Error leyendo timeseries.db: {e}")
    
    # 3. Verificar servidor Flask
    print("\n\n🌐 SERVIDOR WEB - VERIFICACIÓN")
    print("-" * 80)
    
    try:
        import socket
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        result = sock.connect_ex(('127.0.0.1', 5000))
        sock.close()
        
        if result == 0:
            print("✅ Puerto 5000 está ABIERTO (servidor escuchando)")
        else:
            print("❌ Puerto 5000 está CERRADO (servidor NO está ejecutándose)")
            print("\n   SOLUCIÓN: Ejecutar el bot con:")
            print("   > python main.py")
            
    except Exception as e:
        print(f"⚠️  Error verificando puerto: {e}")
    
    # 4. Verificar archivos HTML del dashboard
    print("\n\n📄 ARCHIVOS DASHBOARD")
    print("-" * 80)
    
    dashboard_files = [
        'dashboard.html',
        'dashboard_history.html',
        'dashboard_pro.html',
        'web_interface.py'
    ]
    
    for file in dashboard_files:
        path = Path(file)
        if path.exists():
            print(f"✅ {file} existe")
        else:
            print(f"❌ {file} NO existe")
    
    # 5. Resumen de problemas
    print("\n\n⚠️  PROBLEMAS IDENTIFICADOS Y SOLUCIONES")
    print("-" * 80)
    
    problems = []
    
    # Verificar si hay datos en trading_signals.db
    try:
        conn = sqlite3.connect('trading_signals.db')
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM signals")
        signal_count = cursor.fetchone()[0]
        conn.close()
        
        if signal_count == 0:
            problems.append(
                "📍 NO HAY SEÑALES REGISTRADAS\n"
                "   Causas posibles:\n"
                "   - El bot no ha generado señales aún\n"
                "   - Las señales se generan pero no se guardan en la BD\n"
                "   Solución: Esperar a que el bot genere señales o revisar signal_generator.py"
            )
    except Exception as e:
        problems.append(f"📍 ERROR ACCEDIENDO SIGNALS: {e}")
    
    # Verificar si hay resultados en trading_signals.db
    try:
        conn = sqlite3.connect('trading_signals.db')
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM signals WHERE result IS NOT NULL")
        result_count = cursor.fetchone()[0]
        conn.close()
        
        if result_count == 0:
            problems.append(
                "📍 NO HAY RESULTADOS DE SEÑALES REGISTRADOS\n"
                "   Causas posibles:\n"
                "   - Las señales no se están evaluando\n"
                "   - SignalEvaluator no está actualizando los resultados\n"
                "   Solución: Revisar signal_evaluator.py y su integración en main.py"
            )
    except:
        pass
    
    # Verificar si hay trades ejecutados
    try:
        conn = sqlite3.connect('timeseries.db')
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM trade_executions")
        trade_count = cursor.fetchone()[0]
        conn.close()
        
        if trade_count == 0:
            problems.append(
                "📍 NO HAY TRADES EJECUTADOS\n"
                "   Causas posibles:\n"
                "   - AutoModeTradeExecutor no está siendo llamado\n"
                "   - Los botones de trade no se están clickeando\n"
                "   Solución: Revisar finalize_and_save_signal() en main.py línea 887"
            )
    except:
        pass
    
    if problems:
        print("\n🔴 PROBLEMAS ENCONTRADOS:\n")
        for i, problem in enumerate(problems, 1):
            print(f"{i}. {problem}\n")
    else:
        print("✅ Todo parece estar funcionando correctamente")
    
    print("\n" + "=" * 80)
    print("SIGUIENTE PASO: ")
    print("1. Si puerto 5000 está CERRADO: ejecutar el bot con 'python main.py'")
    print("2. Si no hay señales: esperar o revisar signal_generator.py")
    print("3. Si no hay resultados: revisar signal_evaluator.py")
    print("4. Una vez el bot esté corriendo, abrir http://localhost:5000 en el navegador")
    print("=" * 80)

if __name__ == '__main__':
    diagnose_databases()
