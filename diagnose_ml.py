"""
ML Model Diagnostic Script
Analyzes why ML model has 0% win rate with 202 signals
"""

import sqlite3
import json
import os
import pickle
from datetime import datetime, timedelta

print("="*60)
print("DIAGNOSTICO DEL MODELO ML")
print("="*60)

# 1. Database Analysis
print("\n1. ANALISIS DE BASE DE DATOS")
print("-"*60)
conn = sqlite3.connect('trading_signals.db')
cursor = conn.cursor()

# Get schema
cursor.execute("PRAGMA table_info(signals)")
columns = cursor.fetchall()
print(f"Columnas en tabla signals: {[col[1] for col in columns]}")

# Total signals
cursor.execute("SELECT COUNT(*) FROM signals")
total = cursor.fetchone()[0]
print(f"Total signals: {total}")

# Signals with results
cursor.execute("SELECT COUNT(*) FROM signals WHERE result IS NOT NULL")
completed = cursor.fetchone()[0]
print(f"Signals completadas: {completed}")

# Win/Loss breakdown
cursor.execute("SELECT result, COUNT(*) FROM signals WHERE result IS NOT NULL GROUP BY result")
results = cursor.fetchall()
print(f"Breakdown de resultados:")
for result, count in results:
    print(f"  Result {result}: {count} ({count/completed*100:.1f}%)")

# Recent signals
print("\nUltimas 5 señales:")
cursor.execute("""
    SELECT asset, direction, confidence, result, timestamp 
    FROM signals 
    WHERE result IS NOT NULL 
    ORDER BY timestamp DESC 
    LIMIT 5
""")
for row in cursor.fetchall():
    print(f"  {row[0]} {row[1]} | Conf: {row[2]:.2f} | Result: {row[3]} | {row[4]}")

# Confidence distribution
cursor.execute("SELECT AVG(confidence), MIN(confidence), MAX(confidence) FROM signals")
conf_stats = cursor.fetchone()
print(f"\nConfianza: Avg={conf_stats[0]:.2f}, Min={conf_stats[1]:.2f}, Max={conf_stats[2]:.2f}")

# Asset distribution
cursor.execute("""
    SELECT asset, COUNT(*) as cnt 
    FROM signals 
    GROUP BY asset 
    ORDER BY cnt DESC 
    LIMIT 10
""")
print("\nTop 10 activos:")
for asset, count in cursor.fetchall():
    print(f"  {asset}: {count}")

conn.close()

# 2. Model Files Analysis
print("\n2. ANALISIS DE ARCHIVOS DE MODELO")
print("-"*60)

model_dir = "models"
if os.path.exists(model_dir):
    model_files = [f for f in os.listdir(model_dir) if f.endswith('.pkl')]
    print(f"Archivos de modelo encontrados: {len(model_files)}")
    for mf in model_files[:10]:  # Show first 10
        file_path = os.path.join(model_dir, mf)
        file_size = os.path.getsize(file_path)
        mod_time = datetime.fromtimestamp(os.path.getmtime(file_path))
        print(f"  {mf}: {file_size/1024:.1f}KB, Modified: {mod_time}")
        
        # Try to load and inspect
        try:
            with open(file_path, 'rb') as f:
                model_data = pickle.load(f)
            if isinstance(model_data, dict):
                print(f"    Keys: {list(model_data.keys())}")
                if 'model' in model_data:
                    print(f"    Model type: {type(model_data['model']).__name__}")
        except Exception as e:
            print(f"    Error loading: {e}")
else:
    print("No se encontro directorio 'models'")

# 3. Training Data Quality
print("\n3. CALIDAD DE DATOS DE ENTRENAMIENTO")
print("-"*60)

conn = sqlite3.connect('trading_signals.db')
cursor = conn.cursor()

# Signals in last 30 days
thirty_days_ago = (datetime.now() - timedelta(days=30)).isoformat()
cursor.execute("SELECT COUNT(*) FROM signals WHERE timestamp >= ?", (thirty_days_ago,))
recent_count = cursor.fetchone()[0]
print(f"Señales en ultimos 30 dias: {recent_count}")

# Signals with complete data
cursor.execute("""
    SELECT COUNT(*) FROM signals 
    WHERE result IS NOT NULL 
    AND confidence IS NOT NULL 
    AND timestamp >= ?
""", (thirty_days_ago,))
complete_recent = cursor.fetchone()[0]
print(f"Señales completas (con resultado) en ultimos 30 dias: {complete_recent}")

# Direction distribution
cursor.execute("""
    SELECT direction, COUNT(*) 
    FROM signals 
    WHERE timestamp >= ? 
    GROUP BY direction
""", (thirty_days_ago,))
print("\nDistribucion de direcciones (ultimos 30 dias):")
for direction, count in cursor.fetchall():
    print(f"  {direction}: {count}")

# Win rate by direction
cursor.execute("""
    SELECT direction, 
           SUM(CASE WHEN result = 1 THEN 1 ELSE 0 END) as wins,
           COUNT(*) as total
    FROM signals 
    WHERE result IS NOT NULL AND timestamp >= ?
    GROUP BY direction
""", (thirty_days_ago,))
print("\nWin rate por direccion:")
for direction, wins, total in cursor.fetchall():
    wr = wins/total*100 if total > 0 else 0
    print(f"  {direction}: {wins}/{total} ({wr:.1f}%)")

conn.close()

# 4. Check ML Configuration
print("\n4. CONFIGURACION ML")
print("-"*60)

try:
    with open('config.json', 'r') as f:
        config = json.load(f)
    
    ml_settings = config.get('ml_settings', {})
    print(f"min_confidence: {ml_settings.get('min_confidence', 'N/A')}")
    print(f"min_ml_win_probability: {ml_settings.get('min_ml_win_probability', 'N/A')}")
    print(f"use_xgboost: {ml_settings.get('use_xgboost', 'N/A')}")
    print(f"use_lightgbm: {ml_settings.get('use_lightgbm', 'N/A')}")
    print(f"use_neural_network: {ml_settings.get('use_neural_network', 'N/A')}")
    print(f"retrain_every_n_signals: {ml_settings.get('retrain_every_n_signals', 'N/A')}")
    
    print(f"\nauto_mode enabled: {config.get('auto_mode', {}).get('enabled', 'N/A')}")
    print(f"trade_amount: {config.get('trade_amount', 'N/A')}")
    
except Exception as e:
    print(f"Error leyendo config: {e}")

# 5. Recommendations
print("\n5. DIAGNOSTICO Y RECOMENDACIONES")
print("="*60)

if completed == 0:
    print("[CRITICO] No hay señales completadas. El bot no esta ejecutando trades.")
elif completed > 0 and results[0][0] == 0 and len(results) == 1:
    print("[CRITICO] TODAS las señales perdieron (0% win rate)")
    print("\nPosibles causas:")
    print("1. Señales invertidas (CALL cuando deberia ser PUT)")
    print("2. Timing incorrecto (entrada muy temprana/tardia)")
    print("3. Expiracion incorrecta")
    print("4. Modelo ML no esta siendo usado (predicciones aleatorias)")
    print("5. Indicadores tecnicos mal calibrados")
    
    print("\nAcciones recomendadas:")
    print("1. Verificar que las señales se estan ejecutando correctamente")
    print("2. Revisar logs de ejecucion de trades")
    print("3. Validar que el modelo ML esta cargado y prediciendo")
    print("4. Revisar si hay errores en la logica de direccion (CALL/PUT)")

if recent_count < 50:
    print(f"\n[ADVERTENCIA] Solo {recent_count} señales en 30 dias. Minimo 50 para entrenar.")
    print("Recomendacion: Reducir filtros para generar mas señales de aprendizaje")

if complete_recent < 30:
    print(f"\n[ADVERTENCIA] Solo {complete_recent} señales completas en 30 dias.")
    print("El modelo no tiene suficientes datos recientes para entrenar efectivamente")

print("\n" + "="*60)
