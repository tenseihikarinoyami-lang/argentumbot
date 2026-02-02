#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DIAGNÓSTICO DE CAPTURA DE PRECIOS
Verifica si el bot está obteniendo precios correctamente
"""

import subprocess
import sys
import time
import json
import os

def print_header():
    print("\n" + "="*80)
    print("🔍 DIAGNÓSTICO DE CAPTURA DE PRECIOS - TRADING BOT")
    print("="*80 + "\n")

def check_logs():
    """Revisa los logs recientes del bot"""
    print("📋 LEYENDO LOGS DEL BOT...\n")
    
    log_files = [
        'bot_output.log',
        'bot_test_output.log',
        'bot_error.log',
        'bot_test_err.log'
    ]
    
    for log_file in log_files:
        if os.path.exists(log_file):
            print(f"📄 Leyendo: {log_file}")
            try:
                with open(log_file, 'r', encoding='utf-8', errors='ignore') as f:
                    lines = f.readlines()
                    
                # Buscar problemas clave
                price_errors = [l for l in lines if 'Could not get price' in l]
                ws_connections = [l for l in lines if 'WebSocket' in l or 'WS-LISTENER' in l]
                signal_detections = [l for l in lines if 'Signal detected' in l or 'SIGNAL-GEN' in l]
                
                print(f"\n   ✓ Errores de precio encontrados: {len(price_errors)}")
                if price_errors:
                    for err in price_errors[-5:]:
                        print(f"     • {err.strip()}")
                
                print(f"   ✓ Conexiones WebSocket: {len(ws_connections)}")
                if ws_connections:
                    for ws in ws_connections[-3:]:
                        print(f"     • {ws.strip()}")
                
                print(f"   ✓ Señales detectadas: {len(signal_detections)}")
                if signal_detections:
                    for sig in signal_detections[-3:]:
                        print(f"     • {sig.strip()}")
                else:
                    print(f"     ⚠️  NO SE DETECTARON SEÑALES")
                    
            except Exception as e:
                print(f"   ❌ Error leyendo {log_file}: {e}")
            
            print()

def check_config():
    """Verifica la configuración"""
    print("\n📋 VERIFICANDO CONFIGURACIÓN...\n")
    
    try:
        with open('config.json', 'r') as f:
            config = json.load(f)
        
        print(f"   ✓ Assets configurados: {len(config.get('assets', []))}")
        print(f"   ✓ Broker: {config.get('broker', 'unknown')}")
        print(f"   ✓ Indicadores configurados: {len(config.get('indicators', {}))}")
        print(f"   ✓ Min confidence: {config.get('ml_settings', {}).get('min_confidence', 0)}")
        
        # Verificar que haya activos
        if not config.get('assets'):
            print("\n   ❌ ERROR: No hay activos configurados")
        else:
            print(f"\n   ✓ Primeros 5 activos: {config['assets'][:5]}")
            
    except Exception as e:
        print(f"   ❌ Error leyendo config: {e}")

def check_chrome():
    """Verifica si Chrome está corriendo"""
    print("\n📋 VERIFICANDO CHROME...\n")
    
    try:
        import socket
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        result = sock.connect_ex(('127.0.0.1', 9222))
        sock.close()
        
        if result == 0:
            print("   ✅ Chrome está conectado en puerto 9222")
        else:
            print("   ❌ Chrome NO está conectado")
            print("\n   Para conectar Chrome, ejecuta:")
            print('   chrome.exe --remote-debugging-port=9222')
            
    except Exception as e:
        print(f"   ❌ Error: {e}")

def check_python_deps():
    """Verifica dependencias de Python"""
    print("\n📋 VERIFICANDO DEPENDENCIAS...\n")
    
    deps = ['playwright', 'numpy', 'pandas', 'requests', 'psutil']
    
    for dep in deps:
        try:
            __import__(dep)
            print(f"   ✅ {dep} - OK")
        except:
            print(f"   ❌ {dep} - MISSING")

def analyze_problem():
    """Analiza el problema basado en los logs"""
    print("\n" + "="*80)
    print("🔍 ANÁLISIS DEL PROBLEMA")
    print("="*80 + "\n")
    
    try:
        with open('bot_test_output.log', 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        # Checks
        has_chrome_connection = 'CONECTADO A REAL DATA' in content
        has_websocket_frames = 'PRIMER FRAME RECIBIDO' in content
        has_price_errors = 'Could not get price' in content
        has_signals = 'Signal detected' in content
        has_asset_changes = 'Successfully changed to' in content
        
        print("DIAGNÓSTICO:")
        print(f"\n1. Chrome conectado: {'✅ SÍ' if has_chrome_connection else '❌ NO'}")
        print(f"2. WebSocket frames recibidos: {'✅ SÍ' if has_websocket_frames else '❌ NO'}")
        print(f"3. Errores de precio: {'❌ SÍ (PROBLEMA)' if has_price_errors else '✅ NO'}")
        print(f"4. Señales generadas: {'✅ SÍ' if has_signals else '❌ NO'}")
        print(f"5. Cambios de activos: {'✅ SÍ' if has_asset_changes else '❌ NO'}")
        
        # Diagnóstico final
        print("\n" + "-"*80)
        if has_price_errors and not has_websocket_frames:
            print("🎯 PROBLEMA IDENTIFICADO:")
            print("   El WebSocket NO está capturando datos")
            print("\n✅ SOLUCIÓN:")
            print("   1. Asegurate de que Chrome está en: chrome.exe --remote-debugging-port=9222")
            print("   2. La pestaña Quotex debe estar VISIBLE y ACTIVA")
            print("   3. El bot debe estar en la pantalla de trading (no en login)")
            print("   4. Reinicia el bot")
            
        elif has_price_errors and has_asset_changes:
            print("🎯 PROBLEMA IDENTIFICADO:")
            print("   Los activos cambian pero no hay precios disponibles")
            print("\n✅ SOLUCIÓN:")
            print("   1. Verifica que el gráfico esté cargado completamente")
            print("   2. Espera 5-10 segundos después de cambiar activo")
            print("   3. El problema podría ser timing - el precio se solicita ANTES de que el gráfico cargue")
            print("   4. Agrega delays más largos entre cambios de activo")
            
        elif has_price_errors:
            print("🎯 PROBLEMA IDENTIFICADO:")
            print("   No se pueden obtener precios del DOM o WebSocket")
            print("\n✅ SOLUCIÓN:")
            print("   1. Verifica que Quotex está cargado completamente")
            print("   2. Chrome debe estar en modo de debugging")
            print("   3. Recarga la página manualmente en Chrome")
            print("   4. Reinicia tanto Chrome como el bot")
            
        else:
            print("✅ Todo parece estar funcionando correctamente")
            if not has_signals:
                print("   Pero no hay señales. Esto podría ser normal si acabas de iniciar")
                print("   Las señales deberían aparecer en los próximos 1-2 minutos")
        
    except Exception as e:
        print(f"❌ Error en análisis: {e}")

def main():
    print_header()
    
    print("INICIANDO DIAGNÓSTICO...\n")
    
    check_chrome()
    check_python_deps()
    check_config()
    check_logs()
    analyze_problem()
    
    print("\n" + "="*80)
    print("📊 SIGUIENTE PASO:")
    print("="*80)
    print("\nSi ves 'Could not get price' pero el bot está corriendo:")
    print("\n1. Asegúrate que Chrome está abierto en: chrome.exe --remote-debugging-port=9222")
    print("2. La pestaña debe tener Quotex visible: https://qxbroker.com/es/demo-trade")
    print("3. Espera que el gráfico esté completamente cargado")
    print("4. Reinicia el bot")
    print("\nSi la solución falla, necesitamos ver el video de lo que está pasando.")
    print("="*80 + "\n")

if __name__ == "__main__":
    main()