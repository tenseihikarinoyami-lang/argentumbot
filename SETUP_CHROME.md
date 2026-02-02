# 🔧 Configuración de Chrome para Datos Reales

## ⚠️ PROBLEMA ACTUAL

El bot recibe el error: `Target page, context or browser has been closed`

**Causa**: El navegador se cierra o se desconecta mientras el bot intenta obtener datos.

---

## ✅ SOLUCIÓN: Ejecutar Chrome en Modo Debugging

### **PASO 1: Cerrar todo Chrome**

```powershell
# Terminar todos los procesos de Chrome
Get-Process chrome -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
```

### **PASO 2: Ejecutar Chrome en Modo Debugging**

```powershell
# Para Windows (versión predeterminada)
"C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 https://quotex.com

# O si está en Program Files (x86)
"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 https://quotex.com
```

### **PASO 3: Login en Quotex/Pocket Option**

Una vez que Chrome abra:
1. Inicia sesión con tus credenciales
2. Navega a los activos que quieres tradear
3. **Deja el navegador abierto mientras corre el bot**

### **PASO 4: En otra terminal PowerShell**

```powershell
# Navega al directorio del bot
cd "C:\Users\usuario\Documents\2"

# Activa el virtual environment
.venv\Scripts\Activate.ps1

# Inicia el bot
python main.py
```

---

## 🔍 VERIFICACIÓN

Si todo funciona correctamente, deberías ver:

```
[1/5] Starting browser...
🔍 Conectando al navegador existente...
✅ Conectado a la pestaña: Quotex - Trading Binary Options
   URL: https://quotex.com/trading
   📡 Interceptor de WebSocket activado.
[2/5] Starting signal evaluator...
...
   📊 Obteniendo datos de mercado para todos los activos...
   ✅ Datos reales obtenidos para EUR/USD
   ✅ Datos reales obtenidos para GBP/USD
```

**En lugar de**:

```
⚠️ Error obteniendo el activo del gráfico: Page.evaluate: Target page, context or browser has been closed
[ALERTA] ¡¡¡USANDO DATOS SIMULADOS!!! No se pudo obtener datos reales.
```

---

## 🚀 SCRIPT AUTOMATIZADO (Recomendado)

Crear archivo `run_bot.ps1`:

```powershell
# run_bot.ps1

# 1. Terminar Chrome existente
Write-Host "🛑 Cerrando Chrome..." -ForegroundColor Yellow
Get-Process chrome -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2

# 2. Iniciar Chrome en modo debugging
Write-Host "🚀 Iniciando Chrome en modo debugging..." -ForegroundColor Green
$chromeExe = "C:\Program Files\Google\Chrome\Application\chrome.exe"
if (-not (Test-Path $chromeExe)) {
    $chromeExe = "C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
}
Start-Process $chromeExe -ArgumentList "--remote-debugging-port=9222", "https://quotex.com"

# 3. Esperar a que Chrome se inicie
Write-Host "⏳ Esperando a que Chrome se inicie..." -ForegroundColor Cyan
Start-Sleep -Seconds 5

# 4. Iniciar el bot
Write-Host "🤖 Iniciando Trading Bot..." -ForegroundColor Green
$BotDir = "C:\Users\usuario\Documents\2"
Set-Location $BotDir
.venv\Scripts\Activate.ps1
python main.py
```

**Uso**:
```powershell
powershell -ExecutionPolicy Bypass -File run_bot.ps1
```

---

## 🔧 TROUBLESHOOTING

### Error: "No se pudo conectar al navegador existente"

**Solución**:
```powershell
# Verificar que Chrome está en el puerto 9222
netstat -ano | Select-String 9222

# Si no aparece, Chrome no está en modo debugging. Ejecuta:
"C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222
```

### Error: "Target page has been closed"

**Causas**:
1. ❌ Chrome se cerró accidentalmente
2. ❌ La pestaña se cerró
3. ❌ Chrome se bloqueó

**Solución**:
1. Reinicia Chrome en modo debugging
2. Asegúrate de tener Quotex cargado
3. Verifica que el login esté activo

### Datos aún simulados

**Posibles causas**:
1. Chrome no está en modo debugging (puerto 9222)
2. No hay datos disponibles en el broker (mercado cerrado)
3. Los activos configurados no tienen datos en vivo

**Verificación**:
```powershell
# Verificar que estás conectado a Chrome
python -c "
from broker_capture import BrokerCapture
b = BrokerCapture(broker='quotex', use_existing=True)
b.start(headless=False)
print('Datos candles:', b.candles_data.keys() if b.candles_data else 'Ninguno')
"
```

---

## 📋 CHECKLIST FINAL

- [x] Chrome instalado en `C:\Program Files\Google\Chrome\Application\chrome.exe`
- [x] Chrome ejecutándose en `--remote-debugging-port=9222`
- [x] Sesión iniciada en Quotex/Pocket Option
- [x] Ventana de Chrome abierta y visible
- [x] `.venv` activado correctamente
- [x] `config.json` configurado con activos válidos
- [x] Bot iniciado con `python main.py`

---

## 💡 PRO TIPS

1. **Dejar Chrome visible**: Ayuda a debuggear si algo falla
2. **No cerrar Chrome**: El bot necesita que esté abierto todo el tiempo
3. **Verificar conexión websocket**: Los datos llegan vía WebSocket, verificar que no está bloqueado
4. **Usar headless=False**: Mejor para debugging (es el default)

---

**Con esto, el bot obtendrá datos REALES del broker.** ✅