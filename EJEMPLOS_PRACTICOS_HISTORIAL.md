# 🎓 EJEMPLOS PRÁCTICOS - SISTEMA DE HISTORIAL

## 📌 TABLA DE CONTENIDOS

1. [Ejemplo 1: Usar HistoryService directamente](#ejemplo-1)
2. [Ejemplo 2: Integración con main.py](#ejemplo-2)
3. [Ejemplo 3: Filtros avanzados](#ejemplo-3)
4. [Ejemplo 4: Estadísticas personalizadas](#ejemplo-4)
5. [Ejemplo 5: Descarga CSV programática](#ejemplo-5)
6. [Ejemplo 6: Monitoreo en tiempo real](#ejemplo-6)

---

<a name="ejemplo-1"></a>
## 🎯 EJEMPLO 1: Usar HistoryService directamente

### Caso: Obtener trades enriquecidos y mostrarlos

```python
from history_service import HistoryService
from datetime import datetime

# Crear servicio
history = HistoryService(db_path='timeseries.db')

# Obtener todos los trades de los últimos 30 días
trades = history.get_enriched_trades(days=30, limit=1000)

print(f"Total de trades: {len(trades)}")
print()

# Recorrer trades y mostrar información
for trade in trades:
    print(f"ID: {trade['operation_id']}")
    print(f"Fecha: {trade['timestamp_formatted']}")
    print(f"Activo: {trade['asset_display']}")
    print(f"Dirección: {trade['direction_icon']}")
    print(f"Entrada: {trade['entry_price_formatted']}")
    print(f"Salida: {trade['exit_price_formatted']}")
    print(f"Resultado: {trade['result_icon']}")
    print(f"Ganancia: {trade['profit_formatted']}")
    print(f"Duración: {trade['duration_formatted']}")
    print(f"Modelo: {trade['model_name']}")
    print(f"Confianza: {trade['model_confidence_formatted']}")
    print(f"Estado: {trade['status_icon']}")
    print("-" * 50)
```

**Salida esperada:**
```
Total de trades: 5

ID: OP-000001
Fecha: 29/12/2025, 3:30:00 p.m.
Activo: EUR/USD
Dirección: 📈 CALL
Entrada: 1.07500
Salida: 1.07600
Resultado: ✅ GANANCIA
Ganancia: +10.50
Duración: 5m 30s
Modelo: ML-V2
Confianza: 87.0%
Estado: 🟢 CERRADA
--------------------------------------------------
```

---

<a name="ejemplo-2"></a>
## 🔌 EJEMPLO 2: Integración completa con main.py

### Caso: El bot ejecuta un trade y lo registra en el historial

```python
# En main.py, después de ejecutar un trade

from history_service import HistoryService
from datetime import datetime

# Crear instancia del servicio
history_service = HistoryService(db_path='timeseries.db')

# Simular que el bot ejecutó un trade
trade_data = {
    'id': 1,
    'timestamp': datetime.now().isoformat(),
    'asset': 'EUR/USD',
    'direction': 'CALL',
    'entry_price': 1.0750,
    'entry_time': datetime.now().isoformat(),
    'exit_price': 1.0760,
    'exit_time': datetime.now().isoformat(),
    'result': 'WIN',
    'profit': 10.50,
    'profit_percent': 0.93,
    'status': 'CLOSED',
    'confidence': 0.85,
    'model_name': 'ML-V2',
    'model_confidence': 0.87
}

# Obtener datos enriquecidos
enriched = history_service._enrich_trade(trade_data)

# Usar los datos enriquecidos donde sea necesario
logger.info(f"Trade ejecutado: {enriched['operation_id']} - {enriched['result_icon']}")

# O mostrar en una notificación
notifier.send(f"✅ Trade ganado: {enriched['asset_display']} {enriched['direction_icon']} +{enriched['profit_formatted']}")
```

**Ventaja:** Los datos siempre están uniformemente formateados sin importar dónde se usen.

---

<a name="ejemplo-3"></a>
## 🔍 EJEMPLO 3: Filtros avanzados

### Caso A: Obtener solo trades ganadores

```python
from history_service import HistoryService

history = HistoryService(db_path='timeseries.db')

# Obtener todos los trades
all_trades = history.get_enriched_trades(days=30, limit=10000)

# Filtrar solo ganadores
winners = [t for t in all_trades if t['result_display'] == 'WIN']

print(f"Total trades: {len(all_trades)}")
print(f"Trades ganadores: {len(winners)}")
print(f"Porcentaje: {len(winners)/len(all_trades)*100:.1f}%")
```

### Caso B: Obtener trades de un activo específico

```python
history = HistoryService(db_path='timeseries.db')

# Usar parámetro asset para filtrar
eur_trades = history.get_enriched_trades(
    asset='EUR/USD',
    days=7,
    limit=100
)

print(f"Trades de EUR/USD en últimos 7 días: {len(eur_trades)}")

# Calcular win rate para este activo
wins = len([t for t in eur_trades if t['result_display'] == 'WIN'])
total = len(eur_trades)
win_rate = (wins / total * 100) if total > 0 else 0

print(f"Win rate: {win_rate:.1f}%")
```

### Caso C: Obtener solo trades abiertos

```python
history = HistoryService(db_path='timeseries.db')

# Usar parámetro status
open_trades = history.get_enriched_trades(
    status='OPEN',
    days=30,
    limit=100
)

print(f"Trades abiertos: {len(open_trades)}")

# Mostrar información de cada uno
for trade in open_trades:
    print(f"{trade['operation_id']}: {trade['asset_display']} {trade['direction_icon']} @ {trade['entry_price_formatted']}")
```

### Caso D: Combinación de filtros

```python
history = HistoryService(db_path='timeseries.db')

# EUR/USD cerrados en últimos 7 días
eur_closed = history.get_enriched_trades(
    asset='EUR/USD',
    status='CLOSED',
    days=7,
    limit=100
)

print(f"Trades de EUR/USD cerrados (últimos 7 días): {len(eur_closed)}")

# Mostrar resumen
stats = history.calculate_statistics(eur_closed)
print(f"Ganadas: {stats['wins']}, Pérdidas: {stats['losses']}")
print(f"Win rate: {stats['win_rate']:.1f}%")
```

---

<a name="ejemplo-4"></a>
## 📊 EJEMPLO 4: Estadísticas personalizadas

### Caso A: Análisis de rentabilidad por activo

```python
from history_service import HistoryService

history = HistoryService(db_path='timeseries.db')

# Obtener stats por activo
asset_stats = history.get_asset_statistics(days=30)

print("📊 ANÁLISIS POR ACTIVO")
print("=" * 60)

for asset, stats in asset_stats.items():
    print(f"\n{asset}")
    print(f"  Total operaciones: {stats['total']}")
    print(f"  Ganancias: {stats['wins']} ✅")
    print(f"  Pérdidas: {stats['losses']} ❌")
    print(f"  Ganancia neta: {stats['total_profit']:.2f} $")
    print(f"  Win rate: {stats['win_rate']:.1f}%")
    
    # Destacar mejor y peor activo
    if stats['win_rate'] > 70:
        print(f"  ⭐ Activo rentable")
    elif stats['win_rate'] < 40:
        print(f"  ⚠️ Activo con pérdidas")

print("\n" + "=" * 60)
```

### Caso B: Análisis de modelos

```python
from history_service import HistoryService
from collections import defaultdict

history = HistoryService(db_path='timeseries.db')

# Obtener todos los trades
all_trades = history.get_enriched_trades(days=30, limit=10000)

# Agrupar por modelo
models = defaultdict(list)
for trade in all_trades:
    model = trade.get('model_name', 'Unknown')
    models[model].append(trade)

print("📊 ANÁLISIS POR MODELO")
print("=" * 60)

for model_name, trades in models.items():
    stats = history.calculate_statistics(trades)
    
    print(f"\n{model_name}")
    print(f"  Trades: {len(trades)}")
    print(f"  Ganancia: {stats['wins']} ✅")
    print(f"  Pérdida: {stats['losses']} ❌")
    print(f"  Win rate: {stats['win_rate']:.1f}%")
    print(f"  Confianza promedio: {stats['avg_confidence']:.1f}%")
```

### Caso C: Comparar periodos

```python
from history_service import HistoryService

history = HistoryService(db_path='timeseries.db')

print("📊 ANÁLISIS DE PERIODOS")
print("=" * 60)

periodos = [
    ('Última semana', 7),
    ('Últimas 2 semanas', 14),
    ('Últimos 30 días', 30)
]

for nombre, dias in periodos:
    trades = history.get_enriched_trades(days=dias, limit=10000)
    stats = history.calculate_statistics(trades)
    
    print(f"\n{nombre}:")
    print(f"  Total: {stats['total']}")
    print(f"  Win rate: {stats['win_rate']:.1f}%")
    print(f"  Ganancia total: {stats['total_profit']:.2f}")
```

---

<a name="ejemplo-5"></a>
## 📥 EJEMPLO 5: Descarga CSV programática

### Caso A: Exportar todo el historial

```python
from history_service import HistoryService

history = HistoryService(db_path='timeseries.db')

# Exportar últimos 30 días
csv_content = history.export_to_csv(days=30, limit=10000)

# Guardar a archivo
with open('export_30dias.csv', 'w', encoding='utf-8') as f:
    f.write(csv_content)

print("✅ Archivo exportado: export_30dias.csv")
```

### Caso B: Exportar solo trades ganadores

```python
from history_service import HistoryService

history = HistoryService(db_path='timeseries.db')

# Obtener trades
all_trades = history.get_enriched_trades(days=30, limit=10000)

# Filtrar ganadores
winners = [t for t in all_trades if t['result_display'] == 'WIN']

# Exportar manualmente
import csv

with open('trades_ganadores.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=[
        'operation_id', 'timestamp_formatted', 'asset_display',
        'direction_display', 'entry_price_formatted', 'exit_price_formatted',
        'result_display', 'profit_formatted', 'duration_formatted',
        'model_name', 'model_confidence_formatted'
    ])
    writer.writeheader()
    writer.writerows(winners)

print(f"✅ Exportados {len(winners)} trades ganadores")
```

### Caso C: Exportar por activo

```python
from history_service import HistoryService

history = HistoryService(db_path='timeseries.db')

# Exportar solo EUR/USD
csv_eur = history.export_to_csv(asset='EUR/USD', days=30)

with open('EUR_USD_30dias.csv', 'w', encoding='utf-8') as f:
    f.write(csv_eur)

print("✅ Archivo exportado: EUR_USD_30dias.csv")
```

---

<a name="ejemplo-6"></a>
## 📡 EJEMPLO 6: Monitoreo en tiempo real

### Caso A: Notificaciones cuando hay cambios

```python
from history_service import HistoryService
import time

history = HistoryService(db_path='timeseries.db')

# Guardar último conteo
last_count = 0

while True:
    # Obtener trades actuales
    trades = history.get_enriched_trades(days=1, limit=1000)
    current_count = len(trades)
    
    # Si hay nuevos trades
    if current_count > last_count:
        new_trades = trades[:current_count - last_count]
        
        for trade in new_trades:
            if trade['result_display'] == 'WIN':
                print(f"✅ GANANCIA: {trade['operation_id']} - {trade['profit_formatted']}")
            else:
                print(f"❌ PÉRDIDA: {trade['operation_id']} - {trade['profit_formatted']}")
        
        last_count = current_count
    
    # Esperar 5 segundos
    time.sleep(5)
```

### Caso B: Reporte periódico

```python
from history_service import HistoryService
from datetime import datetime
import time

history = HistoryService(db_path='timeseries.db')

while True:
    # Cada hora
    trades = history.get_enriched_trades(days=1, limit=1000)
    stats = history.calculate_statistics(trades)
    
    print(f"\n📊 REPORTE - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Operaciones: {stats['total']}")
    print(f"  Ganadas: {stats['wins']} ✅")
    print(f"  Perdidas: {stats['losses']} ❌")
    print(f"  Win rate: {stats['win_rate']:.1f}%")
    print(f"  Ganancia: {stats['total_profit']:.2f} $")
    
    # Esperar 1 hora (3600 segundos)
    time.sleep(3600)
```

### Caso C: Alerta si win rate cae

```python
from history_service import HistoryService
import time

history = HistoryService(db_path='timeseries.db')

min_win_rate = 70  # Alerta si cae por debajo de 70%

while True:
    trades = history.get_enriched_trades(days=7, limit=1000)
    stats = history.calculate_statistics(trades)
    
    if stats['win_rate'] < min_win_rate:
        print(f"⚠️ ALERTA: Win rate {stats['win_rate']:.1f}% por debajo de {min_win_rate}%")
        print(f"   Total trades: {stats['total']}")
        print(f"   Ganadas: {stats['wins']}")
        print(f"   Perdidas: {stats['losses']}")
    
    time.sleep(300)  # Revisar cada 5 minutos
```

---

## 🎬 CASO DE USO COMPLETO: DASHBOARD PERSONALIZADO

```python
from history_service import HistoryService
from datetime import datetime
from collections import defaultdict

def print_dashboard():
    """Imprime un dashboard de la situación actual"""
    history = HistoryService(db_path='timeseries.db')
    
    # Obtener datos
    trades_7d = history.get_enriched_trades(days=7, limit=1000)
    trades_30d = history.get_enriched_trades(days=30, limit=10000)
    assets_stats = history.get_asset_statistics(days=7)
    
    # Calcular estadísticas
    stats_7d = history.calculate_statistics(trades_7d)
    stats_30d = history.calculate_statistics(trades_30d)
    
    # Imprimir
    print("\n" + "="*70)
    print(f"📊 DASHBOARD OPERACIONAL - {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    print("="*70)
    
    print("\n📌 ÚLTIMOS 7 DÍAS")
    print(f"  Total: {stats_7d['total']} | Ganadas: {stats_7d['wins']} ✅ | Pérdidas: {stats_7d['losses']} ❌")
    print(f"  Win Rate: {stats_7d['win_rate']:.1f}% | Ganancia: {stats_7d['total_profit']:.2f}")
    
    print("\n📌 ÚLTIMOS 30 DÍAS")
    print(f"  Total: {stats_30d['total']} | Ganadas: {stats_30d['wins']} ✅ | Pérdidas: {stats_30d['losses']} ❌")
    print(f"  Win Rate: {stats_30d['win_rate']:.1f}% | Ganancia: {stats_30d['total_profit']:.2f}")
    
    print("\n📌 POR ACTIVO (Últimos 7 días)")
    for asset, stats in assets_stats.items():
        bar = "█" * int(stats['win_rate']/5) + "░" * (20 - int(stats['win_rate']/5))
        print(f"  {asset:10} {bar} {stats['win_rate']:5.1f}% ({stats['wins']}/{stats['total']})")
    
    print("\n📌 OPERACIONES RECIENTES")
    for trade in trades_7d[:5]:
        print(f"  {trade['operation_id']} | {trade['timestamp_formatted']} | {trade['asset_display']} {trade['direction_icon']} | {trade['result_icon']} {trade['profit_formatted']}")
    
    print("="*70 + "\n")

# Ejecutar cada 30 minutos
if __name__ == '__main__':
    while True:
        print_dashboard()
        import time
        time.sleep(1800)  # 30 minutos
```

---

## 📝 NOTAS IMPORTANTES

1. **Enriquecimiento de datos:** Siempre usa `get_enriched_trades()` para obtener datos formateados
2. **Rendimiento:** Para bases de datos grandes, usa `limit` apropiadamente
3. **Formatos:** Los datos enriquecidos están listos para mostrar sin procesamiento adicional
4. **CSV:** La exportación genera archivos compatibles con Excel automáticamente
5. **Estadísticas:** Siempre usa `calculate_statistics()` para consistencia

---

¡Usa estos ejemplos como base para tus propias integraciones! 🚀
