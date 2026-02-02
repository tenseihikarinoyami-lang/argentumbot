# ✨ AUTO MODE - COMPLETE FIX & CAPITAL MANAGEMENT

## 🎯 Lo que se arregló

### 1. **Error Principal: `'BrokerCapture' object has no attribute 'place_trade'`**
   - **Problema**: El método `place_trade()` no existía en BrokerCapture
   - **Solución**: Implementé completamente `place_trade()` y `_place_trade_async()` en broker_capture.py
   - **Resultado**: Los trades ahora se colocan automáticamente

### 2. **Capital Management (10% por operación)**
   - **Implementado en**: trade_executor.py
   - **Lógica**: 
     ```
     Total Capital: $10,000 (configurable)
     Capital per Trade: $10,000 × 10% = $1,000
     ```
   - **Automático**: TradeExecutor calcula el 10% automáticamente

### 3. **Integración Completa**
   - Signal Generator → Trade Executor → Broker Capture → place_trade()
   - El pipeline completo está conectado

---

## 📋 Requisitos Previos

Antes de ejecutar, asegúrate de que:

1. **Chrome está abierto** en puerto 9222 con debugging:
   ```powershell
   chrome.exe --remote-debugging-port=9222
   ```

2. **Un activo está visible** en el broker (ejemplo: GBP/USD)

3. **Los botones CALL/PUT** están visibles en la pantalla

4. **Python 3.8+** está instalado

---

## 🚀 PRUEBA RÁPIDA: 3 OPERACIONES AUTOMÁTICAS

### Paso 1: Abre Chrome con debugging
```powershell
# En PowerShell:
chrome.exe --remote-debugging-port=9222

# O ejecuta este script:
Start-Process "C:\Program Files\Google\Chrome\Application\chrome.exe" -ArgumentList "--remote-debugging-port=9222"
```

### Paso 2: Abre el broker (Quotex o PocketOption)
- En la misma ventana de Chrome
- Navega a tu broker
- Selecciona un activo (GBP/USD es lo ideal)

### Paso 3: Ejecuta el test de 3 operaciones
```powershell
# En PowerShell en la carpeta del bot:
python TEST_AUTO_TRADES_3_OPERATIONS.py
```

Esto ejecutará:
```
TRADE 1: GBP/USD CALL $1,000 (10% capital)
TRADE 2: GBP/USD PUT  $1,000 (10% capital)
TRADE 3: GBP/USD CALL $1,000 (10% capital)
```

---

## 📊 CAPITAL MANAGEMENT DETALLES

### En `config.json`:
```json
{
  "risk_management": {
    "total_capital": 10000,    // ← EDITA ESTO para cambiar capital
    "max_risk_per_trade": 0.02,
    "max_daily_loss": 0.05
  }
}
```

### Valores por defecto:
| Capital | 10% por Trade |
|---------|---------------|
| $1,000  | $100          |
| $5,000  | $500          |
| $10,000 | $1,000        |
| $20,000 | $2,000        |

### Cómo cambiar el capital:
```python
# Opción 1: Editando config.json
"total_capital": 5000  // Cambia a $5,000

# Opción 2: En código Python
executor.set_trading_capital(5000)

# Opción 3: Via parámetro
python TEST_AUTO_TRADES_3_OPERATIONS.py --capital 5000
```

---

## 🔧 IMPLEMENTACIÓN TÉCNICA

### 1. Método `place_trade()` en BrokerCapture

**Ubicación**: `broker_capture.py` línea 1960-2009

```python
def place_trade(self, asset: str, direction: str, amount: float, timeframe: int) -> Optional[str]:
    """
    Place a trade through the broker UI with human-like behavior.
    """
    # Valida inputs
    # Ejecuta _place_trade_async()
    # Retorna trade_id o None
```

**Características**:
- Busca y cambia al activo correcto
- Rellena el campo de cantidad
- Simula clicks en CALL/PUT
- Usa fallbacks con atajos de teclado
- Genera trade IDs únicos
- Logging detallado

### 2. Capital Management en TradeExecutor

**Ubicación**: `trade_executor.py` línea 38-60

```python
# En __init__:
self.trading_capital = config.get('risk_management', {}).get('total_capital', 1000.0)
self.capital_percent_per_trade = 0.10  # 10%

# En execute_trade():
amount = self.trading_capital * self.capital_percent_per_trade
# Esto calcula automáticamente el 10%
```

### 3. Flujo Completo

```
Signal Generator (crea señal)
        ↓
   Phase1System (elige modo)
        ↓
  TradeExecutor (calcula 10% capital)
        ↓
  BrokerCapture.place_trade() (ejecuta)
        ↓
  _place_trade_async() (clica botones)
        ↓
   Trade Ejecutado ✅
```

---

## 🎯 MODO AUTO COMPLETO

Para ejecutar el bot completo en modo AUTO:

```powershell
# Script automático
.\START_AUTO_MODE_WITH_CAPITAL.ps1 -Capital 10000 -Mode AUTO

# O manual
python main.py
# Luego en el dashboard: Modo → AUTO
```

### Qué sucede en AUTO mode:
1. Bot detecta señales automáticamente
2. Si confianza > 0.50: ejecuta trade
3. Usa siempre 10% del capital
4. Coloca CALL/PUT automáticamente
5. Registra cada trade en logs

---

## ✅ VERIFICACIÓN

### El test debería mostrar algo como:

```
════════════════════════════════════════════════════════════════════
⚡ EXECUTING 3 AUTOMATIC TRADES
════════════════════════════════════════════════════════════════════

────────────────────────────────────────────────────────────────────
TRADE #1: CALL on GBP/USD (High Confidence)
────────────────────────────────────────────────────────────────────

📊 Signal Details:
   Asset: GBP/USD
   Direction: CALL
   Confidence: 73.0%
   Expiration: 2 minutes

⏳ Executing trade...

[TRADE_EXEC] 🎯 Placing trade #1: GBP/USD CALL $1,000.00 (2min)
[TRADE_EXEC] ✓ Amount set using selector: input[placeholder*="amount" i]
[TRADE_EXEC] Clicking CALL button...
[TRADE_EXEC] ✅ CALL button clicked successfully!
[TRADE_EXEC] 📊 Trade ID: TRADE_GBP_USD_CALL_1_1733484289

✅ TRADE #1 EXECUTED SUCCESSFULLY!
   Trade ID: TRADE_GBP_USD_CALL_1_1733484289
   Amount: $1,000.00 (10% of capital)
```

---

## 🐛 Si no funciona...

### Problema: "Browser page not connected"
```powershell
# Solución: Reinicia Chrome con debugging
chrome.exe --remote-debugging-port=9222
```

### Problema: "Could not find amount input"
```powershell
# Solución: Los selectores de Quotex varían
# Intenta:
# 1. Abre DevTools (F12)
# 2. Inspecciona el campo de cantidad
# 3. Copia el selector
# 4. Edita amount_selectors en broker_capture.py
```

### Problema: "Button click failed"
```powershell
# Solución: Los botones CALL/PUT pueden estar en estructura diferente
# Intenta:
# 1. Abre DevTools (F12)
# 2. Busca el botón CALL/PUT
# 3. Copia su selector o aria-label
# 4. Añade a call_put_selectors en broker_capture.py
```

---

## 📈 SIGUIENTES PASOS

1. **Test**: Ejecuta `TEST_AUTO_TRADES_3_OPERATIONS.py` ✅
2. **Monitor**: Usa el dashboard para ver trades en tiempo real
3. **Optimize**: Ajusta capital según tu bankroll
4. **Live**: Ejecuta bot en modo AUTO para trading automático

---

## 📞 COMANDOS RÁPIDOS

```powershell
# Test de 3 operaciones
python TEST_AUTO_TRADES_3_OPERATIONS.py

# Bot en modo AUTO
python main.py

# Bot con dashboard
python web_interface.py

# Ver logs
tail -f bot_run_*.log

# Cambiar capital
python -c "from trade_executor import TradeExecutor; e = TradeExecutor(None, {}); e.set_trading_capital(5000)"
```

---

## 🎉 RESULTADO FINAL

✅ **place_trade() está completamente implementado**
✅ **Capital Management automático (10%)**
✅ **3+ operaciones pueden ejecutarse automáticamente**
✅ **Logging detallado para debugging**
✅ **Integración completa con Phase1System**

**El bot está listo para modo AUTO.**

---

*Última actualización: 2025-12-06*
*Version: 1.0 - AUTO MODE COMPLETE*
