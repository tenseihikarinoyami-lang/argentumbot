"""
Monitor en Tiempo Real para Logs de Rotación [ROTATION-MGR]
Filtra y muestra solo los logs relacionados con AssetRotationManager
"""

import os
import sys
import time
from datetime import datetime
import subprocess

def monitor_logs_realtime():
    """
    Monitorea logs de rotación en tiempo real
    """
    
    print("\n" + "="*80)
    print("🔄 ROTATION LOGS MONITOR - Filtrando logs [ROTATION-MGR]")
    print("="*80)
    print("\nBuscando archivo de log...")
    
    # Buscar archivo de log
    log_file = None
    possible_logs = [
        "logs/trading_bot.log",
        "trading_bot.log",
        "logs/bot.log",
        "bot.log"
    ]
    
    for log_path in possible_logs:
        if os.path.exists(log_path):
            log_file = log_path
            print(f"✅ Encontrado: {log_file}")
            break
    
    if not log_file:
        print("\n❌ No se encontró archivo de log.")
        print("\nPossible locations searched:")
        for p in possible_logs:
            print(f"  - {p}")
        print("\n💡 Inicia el bot primero con: python main.py")
        return
    
    print(f"\n📁 Monitoreando: {log_file}")
    print("="*80)
    print("\nLeyendo últimas 20 líneas del log...\n")
    
    # Leer últimas líneas
    try:
        with open(log_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            rotation_lines = [l for l in lines if '[ROTATION-MGR]' in l]
            
            # Mostrar últimas 20
            for line in rotation_lines[-20:]:
                print(line.strip())
    except Exception as e:
        print(f"❌ Error al leer log: {e}")
        return
    
    print("\n" + "="*80)
    print("⏳ Presiona Ctrl+C para salir del monitor")
    print("="*80 + "\n")
    
    # Monitoreo continuo (Unix-like)
    if sys.platform != 'win32':
        try:
            subprocess.run(['tail', '-f', log_file, '|', 'grep', '[ROTATION-MGR]'], shell=True)
        except KeyboardInterrupt:
            print("\n✅ Monitor detenido")
    else:
        # Para Windows, implementar monitoreo manual
        last_size = os.path.getsize(log_file)
        
        try:
            while True:
                time.sleep(1)
                current_size = os.path.getsize(log_file)
                
                if current_size > last_size:
                    with open(log_file, 'r', encoding='utf-8') as f:
                        f.seek(last_size)
                        new_lines = f.readlines()
                        
                        for line in new_lines:
                            if '[ROTATION-MGR]' in line:
                                print(line.strip())
                    
                    last_size = current_size
        
        except KeyboardInterrupt:
            print("\n\n✅ Monitor detenido")
        except Exception as e:
            print(f"\n❌ Error: {e}")


def show_quick_stats():
    """
    Muestra estadísticas rápidas de rotación
    """
    
    print("\n" + "="*80)
    print("📊 ROTATION QUICK STATS")
    print("="*80)
    
    log_file = None
    for log_path in ["logs/trading_bot.log", "trading_bot.log", "logs/bot.log", "bot.log"]:
        if os.path.exists(log_path):
            log_file = log_path
            break
    
    if not log_file:
        print("❌ No log file found")
        return
    
    try:
        with open(log_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        rotation_logs = [l for l in content.split('\n') if '[ROTATION-MGR]' in l]
        
        # Contar operaciones
        registered = sum(1 for l in rotation_logs if 'registered' in l.lower())
        closed = sum(1 for l in rotation_logs if 'closed' in l.lower())
        locked = sum(1 for l in rotation_logs if 'LOCKED' in l)
        unlocked = sum(1 for l in rotation_logs if 'UNLOCKED' in l)
        
        print(f"\n📈 Estadísticas de Rotación:")
        print(f"   📝 Operaciones Registradas: {registered}")
        print(f"   ✅ Operaciones Cerradas: {closed}")
        print(f"   🔒 Bloqueos de Activos: {locked}")
        print(f"   🔓 Desbloqueos: {unlocked}")
        print(f"   📊 Total Logs ROTATION: {len(rotation_logs)}")
        
        # Activos únicos
        assets_set = set()
        for line in rotation_logs:
            for asset in ['EURUSD', 'GBPUSD', 'USDJPY', 'AUDUSD', 'USDCAD', 'NZDUSD']:
                if asset in line:
                    assets_set.add(asset)
        
        if assets_set:
            print(f"\n   🎯 Activos en Rotación: {', '.join(sorted(assets_set))}")
        
        print("\n" + "="*80)
        
    except Exception as e:
        print(f"❌ Error: {e}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Monitor de logs de rotación")
    parser.add_argument("--stats", action="store_true", help="Mostrar estadísticas rápidas")
    parser.add_argument("--follow", action="store_true", default=True, help="Monitorear en tiempo real (default)")
    
    args = parser.parse_args()
    
    if args.stats:
        show_quick_stats()
    else:
        monitor_logs_realtime()
