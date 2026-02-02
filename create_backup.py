#!/usr/bin/env python3
"""
Script para crear backup completo del bot ARGENTUM
Crea una carpeta respaldo con timestamp y copia todos los archivos críticos
"""

import os
import shutil
from datetime import datetime
from pathlib import Path

def create_backup():
    """Crea backup completo del proyecto"""
    
    # Rutas
    base_path = r'c:\Users\usuario\Documents\2'
    backup_root = os.path.join(base_path, 'respaldo')
    timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
    backup_name = f'argentum_{timestamp}'
    backup_path = os.path.join(backup_root, backup_name)
    
    # Crear carpetas
    os.makedirs(backup_path, exist_ok=True)
    print(f'[OK] Carpeta de backup creada: {backup_path}')
    
    # Archivos críticos a respaldar
    files_to_backup = [
        'main.py',
        'database.py',
        'signal_generator.py',
        'ml_model.py',
        'signal_evaluator.py',
        'web_interface.py',
        'web_interface_history.py',
        'dashboard_history.html',
        'notifications.py',
        'account_risk_manager.py',
        'config.json',
        'indicators.py',
        'position_sizer.py',
        'reinforcement_learning_agent.py',
        'deep_learning_lstm.py',
        'broker_capture.py',
        'real_time_monitor.py',
        'operation_modes.py',
        'phase1_integration.py'
    ]
    
    backed_up = 0
    failed = []
    
    os.chdir(base_path)
    
    for file in files_to_backup:
        try:
            src = os.path.join(base_path, file)
            dst = os.path.join(backup_path, file)
            if os.path.exists(src):
                shutil.copy2(src, dst)
                backed_up += 1
                print(f'  [OK] {file}')
            else:
                failed.append(file)
        except Exception as e:
            failed.append(f'{file} ({str(e)})')
            print(f'  [ERROR] {file}: {str(e)}')
    
    print(f'\n[SUMMARY] RESUMEN DEL BACKUP:')
    print(f'  [OK] Archivos respaldados: {backed_up}')
    print(f'  [MISSING] Archivos no encontrados: {len(failed)}')
    print(f'  [LOCATION] Ubicacion: {backup_path}')
    
    # Crear archivo de log del backup
    log_file = os.path.join(backup_path, 'BACKUP_INFO.txt')
    with open(log_file, 'w') as f:
        f.write(f'BACKUP ARGENTUM\n')
        f.write(f'================\n\n')
        f.write(f'Fecha: {timestamp}\n')
        f.write(f'Archivos respaldados: {backed_up}\n')
        f.write(f'Ubicación: {backup_path}\n')
        f.write(f'\nArchivos:\n')
        for file in files_to_backup:
            status = '[OK]' if file not in failed else '[FAIL]'
            f.write(f'{status} {file}\n')
    
    return backup_path

if __name__ == '__main__':
    backup_location = create_backup()
    print(f'\n[SUCCESS] BACKUP COMPLETADO EXITOSAMENTE')
    print(f'Puedes restaurar desde: {backup_location}')
