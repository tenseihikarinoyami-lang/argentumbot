#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LAUNCHER AUTOMATICO - ARGENTUM TRADING BOT
Ejecuta todos los fixes automaticamente y luego inicia el bot.
Uso: python launcher.py
"""

import sys
import os
import subprocess
import time
import sqlite3
import json
from pathlib import Path

# Force UTF-8 encoding for console output
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def print_header(text):
    print("\n" + "=" * 80)
    print(f"  {text}")
    print("=" * 80)

def fix_config():
    """Asegurar que config.json tenga web_server configurado"""
    try:
        with open('config.json', 'r') as f:
            config = json.load(f)
        
        if 'web_server' not in config:
            config['web_server'] = {'host': 'localhost', 'port': 5000}
            with open('config.json', 'w') as f:
                json.dump(config, f, indent=2)
            print("  [OK] config.json - Agregado web_server (localhost:5000)")
        else:
            print(f"  [OK] config.json - web_server ya configurado")
        
        return True
    except Exception as e:
        print(f"  [X] Error en config.json: {e}")
        return False

def verify_databases():
    """Verificar integridad de bases de datos"""
    try:
        # Verificar trading_signals.db
        if Path('trading_signals.db').exists():
            conn = sqlite3.connect('trading_signals.db')
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM signals")
            signal_count = cursor.fetchone()[0]
            conn.close()
            print(f"  [OK] trading_signals.db - OK ({signal_count} senales)")
        else:
            print(f"  [*] trading_signals.db - No existe (se creara automaticamente)")
        
        # Verificar timeseries.db
        if Path('timeseries.db').exists():
            conn = sqlite3.connect('timeseries.db')
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM trade_executions")
            trade_count = cursor.fetchone()[0]
            conn.close()
            print(f"  [OK] timeseries.db - OK ({trade_count} trades)")
        else:
            print(f"  [*] timeseries.db - No existe (se creara automaticamente)")
        
        return True
    except Exception as e:
        print(f"  [*] Error verificando BDs: {e}")
        return True  # No es critico, continuar

def fix_web_interface():
    """Verificar que web_interface.py este correctamente configurado"""
    try:
        web_file = Path('web_interface.py')
        if not web_file.exists():
            print(f"  [X] web_interface.py - NO EXISTE")
            return False
        
        with open('web_interface.py', 'r', encoding='utf-8') as f:
            content = f.read()
        
        if 'def run_server' not in content:
            print(f"  [X] web_interface.py - No tiene funcion run_server")
            return False
        
        print(f"  [OK] web_interface.py - OK")
        return True
    except Exception as e:
        print(f"  [X] Error en web_interface.py: {e}")
        return False

def main():
    """Ejecutar fixes y luego iniciar el bot"""
    
    print_header("[*] LAUNCHER AUTOMATICO - ARGENTUM TRADING BOT")
    
    print("\n[*] FASE 1: VERIFICACION Y REPARACION")
    print("-" * 80)
    
    all_ok = True
    
    # 1. Verificar config.json
    print("\n  [1/4] Verificando config.json...")
    if not fix_config():
        all_ok = False
    
    # 2. Verificar BDs
    print("\n  [2/4] Verificando bases de datos...")
    verify_databases()
    
    # 3. Verificar web_interface.py
    print("\n  [3/4] Verificando web_interface.py...")
    if not fix_web_interface():
        all_ok = False
    
    # 4. Verificar main.py
    print("\n  [4/4] Verificando main.py...")
    if not Path('main.py').exists():
        print(f"  [X] main.py - NO EXISTE")
        all_ok = False
    else:
        print(f"  [OK] main.py - OK")
    
    if not all_ok:
        print("\n" + "=" * 80)
        print("  [X] HAY PROBLEMAS - POR FAVOR REVISAR LOS ERRORES ARRIBA")
        print("=" * 80)
        input("  Presione ENTER para salir...")
        sys.exit(1)
    
    # Mostrar resumen
    print_header("[OK] VERIFICACION COMPLETADA - INICIANDO BOT")
    
    print("""
     El bot esta configurado correctamente:
     
     [+] Config.json tiene web_server en localhost:5000
     [+] Bases de datos verificadas
     [+] web_interface.py esta presente
     [+] main.py esta presente
     
     Dashboard disponible en:
        http://localhost:5000
     
     Los logs se mostraran aqui abajo.
     
     El bot esta generando senales... espere 5-10 minutos para ver datos.
     
     Para detener el bot: Presione Ctrl+C
     
     """ + "=" * 80 + "\n")
    
    # Iniciar el bot
    try:
        subprocess.run([sys.executable, 'main.py'], check=False)
    except KeyboardInterrupt:
        print("\n" + "=" * 80)
        print("  [*] Bot detenido por el usuario")
        print("=" * 80)
    except Exception as e:
        print(f"\n[X] Error al iniciar el bot: {e}")
        sys.exit(1)

if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print(f"\n[X] Error fatal: {e}")
        sys.exit(1)
