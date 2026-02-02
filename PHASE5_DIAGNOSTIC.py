#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PHASE 5 DIAGNOSTIC - Verificar que Telegram + History esta integrado correctamente
"""

import sys
import os
import json

print("\n" + "="*80)
print("[PHASE 5] DIAGNOSTICO DE INTEGRACION TELEGRAM + HISTORICO")
print("="*80 + "\n")

# 1. Verificar que archivos críticos existen
critical_files = {
    'notifications.py': 'Notificador de Telegram',
    'web_interface.py': 'API endpoints',
    'main.py': 'Bot principal con trade execution',
    'signal_evaluator.py': 'Evaluador de senales con Telegram',
    'database.py': 'Database con historico',
    'dashboard_history.html': 'Dashboard de historico',
    'config.json': 'Configuracion con credenciales Telegram'
}

print("1. VERIFICANDO ARCHIVOS CRITICOS:")
all_exist = True
for file, desc in critical_files.items():
    exists = os.path.exists(file)
    status = "[OK]" if exists else "[ERROR]"
    print(f"   {status} {file:<30} ({desc})")
    if not exists:
        all_exist = False

print()

# 2. Verificar config.json tiene credenciales
print("2. VERIFICANDO CONFIGURACION TELEGRAM:")
try:
    with open('config.json', 'r') as f:
        config = json.load(f)
    
    if 'notifications' in config:
        notif = config['notifications']
        token_ok = 'telegram_token' in notif and notif['telegram_token']
        chat_ok = 'telegram_chat_id' in notif and notif['telegram_chat_id']
        enabled = notif.get('enabled', True)
        
        print(f"   [OK] Seccion 'notifications' existe")
        print(f"   [{'OK' if token_ok else 'ERROR'}] telegram_token: {'Configurado' if token_ok else 'FALTA'}")
        print(f"   [{'OK' if chat_ok else 'ERROR'}] telegram_chat_id: {'Configurado' if chat_ok else 'FALTA'}")
        print(f"   [OK] enabled: {enabled}")
        
        if not (token_ok and chat_ok):
            print("\n   [CRITICO] Faltan credenciales de Telegram en config.json")
            all_exist = False
    else:
        print("   [ERROR] Seccion 'notifications' NO EXISTE en config.json")
        all_exist = False
except Exception as e:
    print(f"   [ERROR] Error leyendo config.json: {e}")
    all_exist = False

print()

# 3. Verificar que imports funcionan
print("3. VERIFICANDO IMPORTS:")
imports_ok = True

try:
    from notifications import Notifier
    print("   [OK] notifications.Notifier importa correctamente")
except Exception as e:
    print(f"   [ERROR] Error importando Notifier: {e}")
    imports_ok = False

try:
    from database import TradingDatabase
    print("   [OK] database.TradingDatabase importa correctamente")
except Exception as e:
    print(f"   [ERROR] Error importando TradingDatabase: {e}")
    imports_ok = False

try:
    from signal_evaluator import SignalEvaluator
    print("   [OK] signal_evaluator.SignalEvaluator importa correctamente")
except Exception as e:
    print(f"   [ERROR] Error importando SignalEvaluator: {e}")
    imports_ok = False

print()

# 4. Verificar métodos en notifications.py
print("4. VERIFICANDO METODOS EN notifications.py:")
try:
    from notifications import Notifier
    notifier_methods = dir(Notifier)
    
    methods_required = [
        'send_signal_notification',
        'send_trade_result',
        'send_telegram_message',
        'send_daily_summary'
    ]
    
    for method in methods_required:
        exists = any(method in m for m in notifier_methods)
        status = "[OK]" if exists else "[ERROR]"
        print(f"   {status} {method:<35} {'EXISTE' if exists else 'FALTA'}")
except Exception as e:
    print(f"   [ERROR] Error verificando metodos: {e}")

print()

# 5. Verificar endpoints en web_interface.py
print("5. VERIFICANDO API ENDPOINTS:")
try:
    with open('web_interface.py', 'r') as f:
        content = f.read()
    
    endpoints = [
        '/api/trades_history',
        '/api/model_history',
        '/api/signals_by_asset',
        '/api/export_trades_csv',
        '/history'
    ]
    
    for endpoint in endpoints:
        exists = endpoint in content
        status = "[OK]" if exists else "[ERROR]"
        print(f"   {status} {endpoint:<35} {'IMPLEMENTADO' if exists else 'FALTA'}")
except Exception as e:
    print(f"   [ERROR] Error verificando endpoints: {e}")

print()

# 6. Verificar integración en signal_evaluator.py
print("6. VERIFICANDO INTEGRACION EN signal_evaluator.py:")
try:
    with open('signal_evaluator.py', 'r') as f:
        content = f.read()
    
    checks = {
        'send_trade_result': 'Notificacion de resultados',
        'PHASE 5': 'Marcador Phase 5',
        'from notifications import Notifier': 'Import de Notifier'
    }
    
    for check, desc in checks.items():
        exists = check in content
        status = "[OK]" if exists else "[ERROR]"
        print(f"   {status} {desc:<40} {'PRESENTE' if exists else 'FALTA'}")
except Exception as e:
    print(f"   [ERROR] Error verificando signal_evaluator: {e}")

print()

# 7. Verificar integración en main.py
print("7. VERIFICANDO INTEGRACION EN main.py:")
try:
    with open('main.py', 'r') as f:
        content = f.read()
    
    checks = {
        'save_trade_execution': 'Guardar execution historico',
        'PHASE 5': 'Marcador Phase 5',
        'database.save_trade_execution': 'Metodo database'
    }
    
    for check, desc in checks.items():
        exists = check in content
        status = "[OK]" if exists else "[ERROR]"
        print(f"   {status} {desc:<40} {'PRESENTE' if exists else 'FALTA'}")
except Exception as e:
    print(f"   [ERROR] Error verificando main.py: {e}")

print()

# 8. Verificar métodos en database.py
print("8. VERIFICANDO METODOS EN database.py:")
try:
    with open('database.py', 'r') as f:
        content = f.read()
    
    methods = [
        'save_trade_execution',
        'get_trade_executions',
        'save_model_history',
        'get_model_history',
        'get_recent_signals'
    ]
    
    for method in methods:
        exists = f'def {method}' in content
        status = "[OK]" if exists else "[ERROR]"
        print(f"   {status} {method:<35} {'EXISTE' if exists else 'FALTA'}")
except Exception as e:
    print(f"   [ERROR] Error verificando database.py: {e}")

print()
print("="*80)
print("RESUMEN:")
if all_exist and imports_ok:
    print("[OK] INTEGRACION COMPLETA - Todo esta en su lugar")
    print("\nProblemas posibles:")
    print("  1. Bot no esta inicializado (run python main.py)")
    print("  2. Telegram token/chat_id incorrectos")
    print("  3. Bot no esta generando senales")
else:
    print("[ERROR] HAY PROBLEMAS - Revisar los errores arriba")

print("="*80 + "\n")
