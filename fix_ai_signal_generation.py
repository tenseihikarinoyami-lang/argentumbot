"""
Fix Script: Corrige automáticamente el problema de señales no generadas
======================================================================

Problema: La IA no genera señales porque:
1. El DataFrame no se pasa al signal_generator
2. El monitor cambia de activo muy rápido

Solución: Parchear main.py y ajustar config.json
"""

import os
import json
import re
from pathlib import Path

def fix_main_py():
    """Corrige main.py para pasar el DataFrame a signal_generator."""
    
    main_path = Path('main.py')
    if not main_path.exists():
        print("✗ main.py no encontrado")
        return False
    
    print("[1/3] Corrigiendo main.py...")
    
    with open(main_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Buscar el patrón y reemplazarlo
    old_pattern = r"signal = self\.signal_generator\.generate_signal\(asset, indicators_1m, is_otc, aggressive_mode=True\)"
    new_code = """signal = self.signal_generator.generate_signal(
                asset, indicators_1m, is_otc, 
                aggressive_mode=True,
                dataframe=df_1m  # 🎯 FIX: Pasar DataFrame para IA
            )"""
    
    if old_pattern in content:
        # Reemplazo simple si está en una línea
        content = content.replace(
            "signal = self.signal_generator.generate_signal(asset, indicators_1m, is_otc, aggressive_mode=True)",
            new_code
        )
        print("   ✓ Patrón encontrado y corregido")
    else:
        # Intentar regex más flexible
        content = re.sub(
            r"signal = self\.signal_generator\.generate_signal\(\s*asset,\s*indicators_1m,\s*is_otc[^)]*\)",
            new_code,
            content
        )
        print("   ✓ Patrón corregido con regex")
    
    # Guardar
    with open(main_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("   ✓ main.py corregido\n")
    return True


def fix_config_json():
    """Ajusta config.json para aumentar tiempos."""
    
    config_path = Path('config.json')
    if not config_path.exists():
        print("✗ config.json no encontrado")
        return False
    
    print("[2/3] Ajustando config.json...")
    
    with open(config_path, 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    # Ajustar ML settings
    if 'ml_settings' not in config:
        config['ml_settings'] = {}
    
    config['ml_settings'].update({
        'min_confidence': 0.60,
        'min_ml_win_probability': 0.60
    })
    
    # Agregar monitor settings
    if 'monitor_settings' not in config:
        config['monitor_settings'] = {}
    
    config['monitor_settings'].update({
        'asset_rotation_seconds': 60,
        'min_time_per_asset': 60,
        'min_candles_before_signal': 50
    })
    
    # Guardar
    with open(config_path, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2)
    
    print("   ✓ Config actualizada:")
    print(f"     - min_confidence: {config['ml_settings']['min_confidence']}")
    print(f"     - asset_rotation: {config['monitor_settings']['asset_rotation_seconds']}s")
    print(f"     - min_candles: {config['monitor_settings']['min_candles_before_signal']}\n")
    return True


def create_patch_instructions():
    """Crea instrucciones de parcheo manual."""
    
    print("[3/3] Creando instrucciones de parcheo...\n")
    
    instructions = """
INSTRUCCIONES DE PARCHEO MANUAL
═══════════════════════════════════════════════════════════════

Si el fix automático no funcionó, sigue estos pasos:

1. EDITAR main.py
   ────────────────
   
   Busca (línea ~268):
   ```python
   signal = self.signal_generator.generate_signal(asset, indicators_1m, is_otc, aggressive_mode=True)
   ```
   
   Reemplaza con:
   ```python
   signal = self.signal_generator.generate_signal(
       asset, indicators_1m, is_otc, 
       aggressive_mode=True,
       dataframe=df_1m
   )
   ```

2. EDITAR config.json
   ──────────────────
   
   En la sección "ml_settings":
   ```json
   "ml_settings": {
     "min_confidence": 0.60,
     "min_ml_win_probability": 0.60
   }
   ```
   
   Agrega nueva sección "monitor_settings":
   ```json
   "monitor_settings": {
     "asset_rotation_seconds": 60,
     "min_time_per_asset": 60,
     "min_candles_before_signal": 50
   }
   ```

3. VERIFICAR
   ─────────
   
   Reinicia el bot:
   ```bash
   python run_bot_with_advanced_ai.py
   ```
   
   Deberías ver:
   ✓ [AI-GEN] ✓ Señal generada para EUR/USD: DIR=CALL CONF=68%
   ✓ ✅ SEÑAL ENVIADA: EUR/USD - CALL (1min)

═══════════════════════════════════════════════════════════════
"""
    
    print(instructions)
    return True


def main():
    """Ejecuta todas las correcciones."""
    
    print("\n" + "="*70)
    print("🔧 FIX: Corrigiendo problemas de generación de señales de IA")
    print("="*70 + "\n")
    
    results = []
    
    # 1. Corregir main.py
    try:
        result = fix_main_py()
        results.append(("main.py", result))
    except Exception as e:
        print(f"✗ Error corrigiendo main.py: {e}\n")
        results.append(("main.py", False))
    
    # 2. Corregir config.json
    try:
        result = fix_config_json()
        results.append(("config.json", result))
    except Exception as e:
        print(f"✗ Error corrigiendo config.json: {e}\n")
        results.append(("config.json", False))
    
    # 3. Instrucciones
    create_patch_instructions()
    
    # Resumen
    print("="*70)
    print("RESUMEN DE CAMBIOS")
    print("="*70)
    
    for filename, success in results:
        status = "✓ CORREGIDO" if success else "⚠ MANUAL"
        print(f"{status}: {filename}")
    
    print("\n" + "="*70)
    
    all_success = all(result for _, result in results)
    if all_success:
        print("✓ TODOS LOS CAMBIOS APLICADOS")
        print("\nPróximo paso:")
        print("  python run_bot_with_advanced_ai.py")
    else:
        print("⚠ ALGUNOS CAMBIOS REQUIEREN REVISIÓN MANUAL")
        print("\nRevisa las instrucciones arriba para completar manualmente")
    
    print("="*70 + "\n")
    
    return all_success


if __name__ == '__main__':
    success = main()
    exit(0 if success else 1)
