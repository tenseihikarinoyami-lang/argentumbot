import time
from datetime import datetime
import importlib
import sys

print("[TEST] Iniciando prueba end-to-end con 5 señales en vivo...")

try:
    Database = importlib.import_module('database').TradingDatabase
    BrokerCapture = importlib.import_module('broker_capture').BrokerCapture
    SignalEvaluator = importlib.import_module('signal_evaluator').SignalEvaluator
except Exception as e:
    print(f"[TEST][FATAL] No se pudieron importar módulos requeridos: {e}")
    sys.exit(1)

# Inicializar componentes
print("[TEST] Inicializando base de datos...")
db = Database()

print("[TEST] Conectando con navegador y broker...")
broker = BrokerCapture(broker='quotex', use_existing=True)
broker.start(headless=False)

print("[TEST] Iniciando evaluator en background...")
evaluator = SignalEvaluator(database=db, broker_capture=broker)
evaluator.start_monitoring()

# Configurar callback para ver resultados en tiempo real
results = []

def on_eval(asset, result):
    ts = datetime.now().strftime('%H:%M:%S')
    print(f"[TEST][{ts}] Resultado recibido: {asset} -> {result}")
    results.append(result)

evaluator.on_signal_evaluated = on_eval

# Selección de activos de prueba (priorizar OTC y majors)
# Fijar un único activo para toda la prueba (evita cambios entre activos)
assets = [
    "NZD/CAD (OTC)",
    "NZD/CAD (OTC)",
    "NZD/CAD (OTC)",
    "NZD/CAD (OTC)",
    "NZD/CAD (OTC)",
]

# Intentar obtener payout por activo
print("[TEST] Verificando payouts...")
asset_payouts = {}
for a in assets:
    try:
        p = broker.get_asset_payout(a)
        asset_payouts[a] = p
        print(f"   - {a}: payout={p}%")
    except Exception as e:
        print(f"   - {a}: payout no disponible ({e})")
        asset_payouts[a] = 85

# Crear 5 señales
pending = 0
signal_ids = []
print("[TEST] Generando/registrando 5 señales...")
for idx, asset in enumerate(assets):
    if pending >= 5:
        break
    try:
        # Cambiar activo para asegurar datos en gráfico
        broker.change_asset_on_chart(asset)
        # Espera ampliada para asegurar datos WebSocket del activo seleccionado
        time.sleep(4)
        # Obtener precio actual como entry
        price = broker.get_current_price(asset)
        if price is None:
            print(f"   ⚠️  No hay precio para {asset}, saltando...")
            continue
        # Alternar dirección para variar
        direction = 'CALL' if idx % 2 == 0 else 'PUT'
        timeframe = 1  # 1 minuto para test rápido
        payout = asset_payouts.get(asset, 85)
        indicators = {"test": True, "ts": datetime.now().isoformat()}
        # Guardar señal en DB
        sid = db.save_signal(asset=asset, timeframe=timeframe, direction=direction,
                             confidence=0.75, indicators=indicators, entry_price=price, payout=payout)
        signal_ids.append(sid)
        # Registrar en evaluator
        evaluator.add_signal_to_monitor(signal_id=str(sid), asset=asset, timeframe=timeframe,
                                        direction=direction, entry_price=price, payout=payout, notified=True)
        print(f"   ✅ Señal {sid}: {asset} {direction} @ {price} tf={timeframe}m payout={payout}%")
        pending += 1
        time.sleep(0.5)
    except Exception as e:
        print(f"   ❌ Error creando señal para {asset}: {e}")

# Esperar hasta evaluar todas (timeframe 1m + margen)
wait_seconds = 90
print(f"[TEST] Esperando {wait_seconds}s a que expiren y se evalúen las señales...")
for i in range(wait_seconds):
    time.sleep(1)

# Recuperar resultados desde DB
print("[TEST] Recuperando resultados desde la base de datos...")
from sqlite3 import connect
conn = connect('trading_signals.db')
cur = conn.cursor()
if signal_ids:
    placeholders = ','.join('?' for _ in signal_ids)
    cur.execute(f"SELECT id, asset, direction, entry_price, exit_price, result, profit FROM signals WHERE id IN ({placeholders}) ORDER BY id", signal_ids)
    rows = cur.fetchall()
else:
    rows = []
conn.close()

print("\n[TEST] Resultados:")
wins=losses=draws=0
for r in rows:
    sid, a, d, ep, xp, res, prof = r
    print(f" - ID {sid} | {a} {d} | entry={ep} exit={xp} | result={res} profit={prof}")
    if res == 'win': wins+=1
    elif res == 'loss': losses+=1
    elif res == 'draw': draws+=1

print(f"\n[TEST] Resumen -> wins={wins} losses={losses} draws={draws} total={len(rows)}")

print("[TEST] Finalizando evaluator...")
evaluator.stop_monitoring()
print("[TEST] Prueba completada.")
