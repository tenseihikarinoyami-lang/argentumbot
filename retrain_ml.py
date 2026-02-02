"""
Force ML Model Retraining
Retrain models with existing 202 signals and save to models/ directory
"""

import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ml_model import MLTradingModel
from database import TradingDatabase
import json

print("="*60)
print("FORZANDO REENTRENAMIENTO DE MODELOS ML")
print("="*60)

# Load config
with open('config.json', 'r') as f:
    config = json.load(f)

# Initialize components
print("\n1. Inicializando componentes...")
database = TradingDatabase()
ml_model = MLTradingModel(config)

# Check current data
print("\n2. Verificando datos disponibles...")
stats = database.get_statistics()
print(f"   Total signals: {stats.get('total', 0)}")
print(f"   Win rate: {stats.get('win_rate', 0):.1f}%")

# Force training
print("\n3. Iniciando entrenamiento...")
print("   (Esto puede tomar 1-2 minutos)")
success = ml_model.train(database, initial_training=True)

if success:
    print("\n✅ ENTRENAMIENTO COMPLETADO")
    
    # Verify models were saved
    print("\n4. Verificando modelos guardados...")
    models_dir = 'models'
    if os.path.exists(models_dir):
        model_files = [f for f in os.listdir(models_dir) if f.endswith('.pkl')]
        print(f"   Archivos de modelo creados: {len(model_files)}")
        for mf in sorted(model_files):
            file_size = os.path.getsize(os.path.join(models_dir, mf))
            print(f"   - {mf}: {file_size/1024:.1f}KB")
    else:
        print("   ❌ Directorio 'models' no fue creado")
    
    # Test loading
    print("\n5. Probando carga de modelos...")
    test_ml = MLTradingModel(config)
    if test_ml.is_trained:
        print("   ✅ Modelos cargados correctamente")
    else:
        print("   ❌ No se pudieron cargar modelos")
    
    print("\n" + "="*60)
    print("RESUMEN")
    print("="*60)
    print(f"Estado: {'✅ EXITOSO' if success else '❌ FALLIDO'}")
    print(f"Modelos entrenados: {test_ml.is_trained}")
    print(f"\nPróximo paso: Reiniciar el bot para usar los nuevos modelos")
    
else:
    print("\n❌ ENTRENAMIENTO FALLIDO")
    print("Revisa los logs arriba para ver el error")

print("\n" + "="*60)
