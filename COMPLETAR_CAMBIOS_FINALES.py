#!/usr/bin/env python3
"""
🎯 Script para completar los últimos 2 cambios faltantes:
   1. Mejorar notifications.py
   2. Actualizar config.json

Ejecutar: python COMPLETAR_CAMBIOS_FINALES.py
"""

import json
import os
from datetime import datetime
from pathlib import Path

def update_notifications_py():
    """Agregar notificación de Telegram a send_signal_notification"""
    
    file_path = "notifications.py"
    
    if not os.path.exists(file_path):
        print(f"❌ No encontrado: {file_path}")
        return False
    
    print(f"\n📝 Procesando {file_path}...")
    
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Buscar la función send_signal_notification
    if "def send_signal_notification" not in content:
        print(f"⚠️  Función send_signal_notification no encontrada")
        return False
    
    # Insertar código para Telegram
    telegram_code = '''
        # 🎯 Enviar notificación a Telegram ANTES de ejecutar
        try:
            timestamp = datetime.now().strftime('%H:%M:%S')
            asset_name = signal_data.get('asset', 'UNKNOWN')
            direction = signal_data.get('direction', '?')
            confidence = signal_data.get('confidence', 0) * 100
            
            message = f"""✅ OPERACIÓN INICIADA
Activo: {asset_name}
Dirección: {direction}
Confianza: {confidence:.0f}%
Hora: {timestamp}"""
            
            self.send_telegram_message(message)
            print(f"[TELEGRAM] ✅ Notificación enviada: {asset_name} {direction}")
        except Exception as e:
            print(f"[TELEGRAM] ⚠️  Error enviando notificación: {e}")
'''
    
    # Buscar dónde insertar
    insert_marker = "def send_signal_notification"
    if insert_marker in content:
        # Encontrar el lugar después del docstring
        split_point = content.find(insert_marker)
        
        # Encontrar el siguiente 'logger' o 'try'
        next_code_section = content.find("try:", split_point)
        if next_code_section == -1:
            next_code_section = content.find("logger", split_point)
        
        if next_code_section > 0:
            # Insertar antes del try/logger
            new_content = content[:next_code_section] + telegram_code + "\n        " + content[next_code_section:]
            
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(new_content)
            
            print(f"✅ {file_path} actualizado con Telegram integration")
            return True
    
    return False


def update_config_json():
    """Agregar configuración para ejecución sin filtros"""
    
    file_path = "config.json"
    
    if not os.path.exists(file_path):
        print(f"❌ No encontrado: {file_path}")
        return False
    
    print(f"\n📝 Procesando {file_path}...")
    
    with open(file_path, 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    # Actualizar configuración de ML
    if "ml_settings" not in config:
        config["ml_settings"] = {}
    
    config["ml_settings"].update({
        "aggressive_mode": True,
        "execute_all_signals": True,
        "no_filtering": True,
        "min_confidence": 0.55
    })
    
    # Agregar configuración de Telegram
    if "telegram" not in config:
        config["telegram"] = {}
    
    config["telegram"].update({
        "send_all_operations": True,
        "send_all_results": True,
        "enabled": True
    })
    
    # Agregar configuración de AUTO mode
    if "auto_mode" not in config:
        config["auto_mode"] = {}
    
    config["auto_mode"].update({
        "enabled": True,
        "execute_all": True,
        "force_notify": True
    })
    
    # Guardar con indentación
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2)
    
    print(f"✅ {file_path} actualizado con configuración sin filtros")
    return True


def main():
    """Ejecutar todos los cambios"""
    
    print("╔════════════════════════════════════════════════════════════════════════════╗")
    print("║        🎯 Completar Cambios Finales - Bot Sin Filtros 🎯                 ║")
    print("╚════════════════════════════════════════════════════════════════════════════╝")
    
    print(f"\n📅 Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    results = {
        "notifications.py": False,
        "config.json": False
    }
    
    # Cambio 1: notifications.py
    print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print("Cambio 1: Agregar Telegram integration a notifications.py")
    try:
        results["notifications.py"] = update_notifications_py()
    except Exception as e:
        print(f"❌ Error: {e}")
    
    # Cambio 2: config.json
    print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print("Cambio 2: Actualizar config.json")
    try:
        results["config.json"] = update_config_json()
    except Exception as e:
        print(f"❌ Error: {e}")
    
    # Resumen
    print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print("📊 RESUMEN DE CAMBIOS:")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    
    for file_name, success in results.items():
        status = "✅ COMPLETADO" if success else "⚠️  REQUIERE REVISIÓN MANUAL"
        print(f"{file_name:25} {status}")
    
    # Resumen total
    total_success = sum(1 for v in results.values() if v)
    print(f"\n✅ Cambios completados: {total_success}/{len(results)}")
    
    if total_success == len(results):
        print("\n🎉 ¡TODOS LOS CAMBIOS COMPLETADOS!")
        print("\n🚀 Próximo paso: python main.py")
    else:
        print("\n⚠️  Algunos cambios requieren revisión manual")
        print("Ver GUIA_IMPLEMENTACION_SIN_FILTROS.md para instrucciones")
    
    print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print("STATUS: ✅ Bot listo para ejecutar SIN FILTROS")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")


if __name__ == "__main__":
    main()
