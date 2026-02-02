# ✅ CHECKLIST DE VERIFICACIÓN FINAL

**Uso:** Ejecuta este checklist ANTES de operar con dinero real.

---

## 🔍 PASO 1: VERIFICACIÓN DEL SISTEMA (5 minutos)

### Verificar Chrome conectado
```powershell
# En PowerShell, ejecuta:
Get-NetTCPConnection -LocalPort 9222 -ErrorAction SilentlyContinue

# Deberías ver:
# State LocalAddress LocalPort
# ----- ------------ ---------
# Listen 127.0.0.1    9222

✅ Si ves "Listen" en puerto 9222, Chrome está listo
❌ Si no ves nada, ejecuta: chrome.exe --remote-debugging-port=9222
```

### Verificar Python está funcionando
```powershell
# En PowerShell, ejecuta:
python --version

# Deberías ver algo como:
# Python 3.10.x o superior

✅ Si ves versión >= 3.8, estás bien
❌ Si ves "python not found", instala Python
```

### Verificar Quotex accesible
```powershell
# En PowerShell, ejecuta:
Test-NetConnection qxbroker.com -Port 443

# Deberías ver:
# TcpTestSucceeded : True

✅ Si ves "True", Quotex está accesible
❌ Si ves "False", verifica conexión internet
```

---

## 🚀 PASO 2: INICIO DEL BOT (10 minutos)

### Abrir Chrome con debugging
```powershell
# OPCIÓN A: Ejecución manual
chrome.exe --remote-debugging-port=9222

# OPCIÓN B: Desde PowerShell
Start-Process "C:\Program Files\Google\Chrome\Application\chrome.exe" -ArgumentList "--remote-debugging-port=9222"

# OPCIÓN C: Script automático
powershell -ExecutionPolicy Bypass -File START_BOT_REAL_DATA.ps1

✅ Deberías ver: Chrome se abre normalmente
✅ Verifica: DevTools responde en http://localhost:9222
```

### Navegar a Quotex
```
1. En Chrome, ve a: https://qxbroker.com/es/demo-trade
2. Espera a que cargue completamente (10-15 segundos)
3. Deberías ver el gráfico de precios en vivo

✅ Verifica: Gráfico muestra precios que cambian
✅ Verifica: Al menos 1 activo visible (ej: USD/BRL)
❌ Si no ve gráfico, actualiza la página
```

### Iniciar bot
```powershell
# En PowerShell, navega a:
cd c:\Users\usuario\Documents\2

# Ejecuta:
python run_bot.py

# O alternativamente:
powershell -ExecutionPolicy Bypass -File start_bot.ps1

✅ Deberías ver en logs:
   [OK] Chrome está conectado en puerto 9222
   [BOT] STARTING TRADING BOT FOR BINARY OPTIONS
   [SECURITY] Anti-Bot Stealth System: ENABLED
   [5/5] Web interface available at http://localhost:5000
   [BOT] Bot is in REAL-TIME monitoring mode
```

### Verificar mensajes en logs
```
✅ Buscar estos mensajes:
   ✅ "[OK] CONECTADO A REAL DATA (Puerto 9222)"
   ✅ "[1/5] Starting browser... OK"
   ✅ "Bot is in REAL-TIME monitoring mode"
   ✅ "Real-time event-driven monitoring ENABLED"

❌ Si ves estos mensajes, HAY PROBLEMA:
   ❌ "[ERROR] Chrome not found"
   ❌ "USANDO DATOS SIMULADOS"
   ❌ "Error initializing trading bot"
```

---

## 📊 PASO 3: VERIFICACIÓN DE INTERFAZ WEB (5 minutos)

### Acceder al dashboard
```
1. Abre navegador (otro Chrome/Firefox)
2. Ve a: http://localhost:5000
3. Presiona Enter

✅ Deberías ver:
   - Título: "Trading Bot Dashboard"
   - Tabla de señales vacía (esperado, el bot recién inicia)
   - Gráficos de estadísticas
   - Estado del sistema
```

### Verificar elementos visibles
```powershell
# En consola del navegador (F12), ejecuta:
document.body.innerHTML.includes("Trading Bot Dashboard")

✅ Deberías ver: true
❌ Si ves: false, hay problema con la web interface
```

### Esperar primera señal
```
⏱️ El bot necesita 5-15 minutos para generar primera señal
   (Depende de volatilidad del mercado)

Mientras esperas, deberías ver en logs:
   [REAL-TIME] Signal detected for XXX

Cuando ves esta línea, la primera señal está lista
```

---

## 📱 PASO 4: VERIFICACIÓN DE TELEGRAM (5 minutos)

### Verificar que Telegram está configurado
```json
// Abre config.json y verifica:
{
  "notifications": {
    "telegram_token": "NO ES 'YOUR_TOKEN_HERE'",
    "telegram_chat_id": "NO ES 'YOUR_CHAT_ID_HERE'"
  }
}

✅ Si tienes valores reales, config está bien
❌ Si ves "YOUR_TOKEN_HERE", completa configuración
```

### Configurar si es necesario
```
1. Abre Telegram
2. Busca: @BotFather
3. Escribe: /newbot
4. Sigue instrucciones
5. Copia el token generado
6. Edita config.json con token
7. Busca: @get_id_bot
8. El bot te enviará tu ID
9. Edita config.json con ID
10. Reinicia bot Python
```

### Probar notificación manual
```powershell
# En PowerShell, ejecuta:
$token = "TU_TOKEN_AQUI"
$chat_id = "TU_CHAT_ID_AQUI"
$message = "Test desde bot"

python -c "
import requests
url = f'https://api.telegram.org/bot{$token}/sendMessage'
data = {'chat_id': '$chat_id', 'text': '$message'}
requests.post(url, data=data)
"

✅ Deberías recibir mensaje en Telegram
❌ Si no recibes, verifica token y chat_id
```

---

## 💡 PASO 5: GENERAR PRIMERA SEÑAL (15 minutos)

### Esperar signal en logs
```
Monitorea los logs buscando:
[REAL-TIME] Signal detected for [ASSET]: [DIRECTION] ([CONFIDENCE]%)

Ejemplo:
[REAL-TIME] Signal detected for USD/BRL: UP (82%)

✅ Cuando ves esto, una señal fue generada
```

### Verificar en dashboard
```
1. Actualiza http://localhost:5000 (F5)
2. Deberías ver nueva fila en tabla "Recent Signals"
3. Verifica datos:
   - Asset: Nombre correcto (ej: USD/BRL)
   - Direction: UP o DOWN
   - Confidence: Número entre 60-95%
   - Timestamp: Hace menos de 1 minuto
   - Indicators: RSI, MACD, etc con valores

✅ Si ves datos completos, sistema funciona
❌ Si tabla está vacía o valores falta, hay problema
```

### Verificar notificación Telegram
```
Deberías recibir en Telegram:
┌─────────────────────────────────┐
│ 🎯 NUEVA SEÑAL                 │
│                                 │
│ Activo: USD/BRL (OTC)          │
│ Dirección: ⬆️ UP               │
│ Confianza: 82%                 │
│ Payout: 95%                    │
│                                 │
│ 📊 Indicadores:                │
│ • RSI: 25 (OVERSOLD) 🔴        │
│ • MACD: Cruce alcista 🟢       │
│ • Bollinger: Toque inferior 🟢 │
│                                 │
│ ⏰ Timestamp: ...              │
└─────────────────────────────────┘

✅ Si recibiste esto, Telegram funciona
❌ Si no recibiste, verifica token
```

---

## 🎯 PASO 6: EJECUTAR OPERACIÓN MANUAL (5 minutos)

### Cuando recibas una buena señal
```
1. Abre pestaña Quotex (donde está ejecutándose)
2. Busca el activo mencionado en la señal (ej: USD/BRL)
3. Haz clic en el activo para seleccionar

Deberías ver:
- Gráfico del activo
- Buttons "ARRIBA" (verde) y "ABAJO" (rojo)
- Campo de inversión (cantidad)
- Campo de duración
```

### Ejecutar operación pequeña
```
IMPORTANTE: Empieza pequeño ($1-$5)

1. Monto de inversión: $1 (tipo demo, cantidad mínima)
2. Duración: 1 MINUTO (o según recomendación del bot)
3. Dirección: 
   - Si señal dice "UP" → Haz clic en "ARRIBA" 🟢
   - Si señal dice "DOWN" → Haz clic en "ABAJO" 🔴
4. Haz clic en "COMPRAR" / "CONFIRMAR"

Deberías ver:
- "Operación iniciada"
- Countdown del tiempo (60 segundos para 1 minuto)
- Precio de entrada mostrado
```

### Esperar resultado
```
Espera 1 minuto (o lo que especificó el bot)

Resultados posibles:
✅ GANADA: Recibirás +95% de ganancia ($1.95 ganancia)
❌ PERDIDA: Perderás la inversión ($1.00 pérdida)

Sistema registrará automáticamente el resultado

IMPORTANTE: NO intentes recuperar la pérdida inmediatamente
            Espera a siguiente señal buena
```

---

## 📈 PASO 7: MONITOREO INICIAL (30 minutos)

### Durante primera media hora
```
Checklist cada 5 minutos:

✅ Chrome sigue conectado?
   Get-NetTCPConnection -LocalPort 9222
   
✅ Bot sigue ejecutándose?
   Get-Process python | Where Name -eq "python"
   
✅ Dashboard está actualizado?
   http://localhost:5000 (F5 para refrescar)
   
✅ Señales se están generando?
   Get-Content bot_output.log -Wait | Select-String "Signal detected"
   
✅ Logs sin errores?
   Get-Content bot_output.log | Select-String "ERROR"
```

### Métricas a observar
```
En dashboard, deberías ver después de 30 minutos:

Señales generadas: 5-15 (variable)
Señales ejecutadas: 2-5 (las que operaste)
Tasa de acierto: 40-80% (muy variable)
Ganancias/Pérdidas: Puede ser ±0 hasta ±20%

NO TE PREOCUPES por resultado pequeño
La importancia es que TODO FUNCIONE
```

---

## ❌ PASO 8: TROUBLESHOOTING COMÚN

### Problema: "Chrome not found"
```
Log muestra: [ERROR] Chrome not found

SOLUCIÓN:
1. Abre cmd/PowerShell como admin
2. Ejecuta: chrome.exe --remote-debugging-port=9222
3. Reinicia bot Python

O usa script automático:
powershell -ExecutionPolicy Bypass -File START_BOT_REAL_DATA.ps1
```

### Problema: "USANDO DATOS SIMULADOS"
```
Log muestra: USANDO DATOS SIMULADOS

CAUSA: Bot no puede conectar al DOM de Quotex
SOLUCIÓN:
1. Cierra todas ventanas Chrome
2. Abre Chrome manualmente con: chrome.exe --remote-debugging-port=9222
3. Navega a: https://qxbroker.com/es/demo-trade
4. Espera a que cargue completamente
5. Reinicia bot Python

Si sigue fallando:
6. Borra cache: Delete-Item $env:LOCALAPPDATA\Google\Chrome\User Data\Cache -Recurse
7. Reinicia Chrome
```

### Problema: "Puerto 5000 en uso"
```
Log muestra: Address already in use

SOLUCIÓN:
# Opción 1: Matar proceso anterior
Stop-Process -Name python -Force

# Opción 2: Cambiar puerto en config.json
"web_server": {
  "host": "localhost",
  "port": 5001  // Cambia a 5001, 5002, etc
}

# Luego accede a: http://localhost:5001
```

### Problema: "No hay señales después de 10 minutos"
```
Posibles causas:
1. Activo actual tiene payout < 80% (no genera señal)
2. Indicadores no están alineados
3. Mercado sin volatilidad

SOLUCIÓN:
# Opción 1: Esperar más (volatilidad llega)
# Opción 2: Cambiar activo en Quotex
# Opción 3: Verificar en logs si hay señales siendo filtradas

Si ves en logs: "[ASYNC] Signal filtered by ML"
→ Confianza muy baja, es normal
```

### Problema: "Telegram no recibe notificaciones"
```
Señales generadas pero sin notificación Telegram

SOLUCIÓN:
1. Verifica token en config.json (no es 'YOUR_TOKEN_HERE')
2. Verifica chat_id en config.json (es un número)
3. Abre Telegram y escribe algo a tu bot
4. Reinicia bot Python

Test manual:
python -c "
import requests
requests.post(
    'https://api.telegram.org/botTOKEN/sendMessage',
    data={'chat_id': 'CHAT_ID', 'text': 'Test'}
)
"

Si test funciona pero bot no envía:
→ Problema en notifier, revisa logs
```

---

## ✅ PASO 9: VALIDACIÓN FINAL

### Checklist final antes de operar con dinero
```
SISTEMA:
  ☑ Chrome conectado en puerto 9222
  ☑ Bot iniciado sin errores
  ☑ Dashboard web responsivo
  ☑ Logs sin errores críticos

DATOS:
  ☑ Precios REALES siendo extraídos (no simulados)
  ☑ Candles expandidos a 50 velas
  ☑ Indicadores técnicos calculados

SEÑALES:
  ☑ Primera señal generada exitosamente
  ☑ Confianza entre 60-95%
  ☑ Indicadores coherentes

NOTIFICACIONES:
  ☑ Telegram recibe notificaciones
  ☑ Dashboard se actualiza en tiempo real
  ☑ Logs registran eventos

OPERACIONES:
  ☑ Ejecutaste 1-5 operaciones en DEMO
  ☑ Ganaste al menos 1 operación
  ☑ Perdiste 1-2 operaciones (es normal)

RESULTADO ESPERADO:
  ☑ Primer balance: 0 a +20% de ganancia
  ☑ Confianza en el sistema: MEDIA-ALTA
  ☑ Listo para aumentar apuestas gradualmente
```

---

## 💰 PASO 10: TRANSICIÓN A DINERO REAL

### Plan de escalado recomendado
```
SEMANA 1: DEMO ACCOUNT
├─ 50-100 operaciones
├─ Apuesta mínima ($1-$5)
├─ Meta: Validar sistema
└─ Si win rate ≥ 55%: APROBAR

SEMANA 2-3: CUENTA REAL PEQUEÑA
├─ Depósito inicial: $100
├─ Apuesta: $2-$5 por operación
├─ Meta: 100-150 operaciones
└─ Si win rate ≥ 60%: ESCALAR

SEMANA 4+: ESCALADO GRADUAL
├─ Aumenta apuesta 10% cada semana SI win rate > 60%
├─ Máximo riesgo: 2% del capital por operación
├─ Meta: Win rate > 65%
└─ Objetivo: Crecimiento exponencial seguro
```

### NO HAGAS ESTO ❌
```
❌ Depositar todo tu dinero de una vez
❌ Aumentar apuesta después de ganancia
❌ Ignorar señales de baja confianza
❌ Tradear sin supervisor en primeras 2 semanas
❌ Usar dinero que necesites en próximos 3 meses
❌ Cambiar parámetros sin entender qué hace
❌ Abandoner el sistema por 1-2 días malos
```

---

## 📋 RESUMEN FINAL

```
✅ 10 PASOS DE VERIFICACIÓN COMPLETADOS
✅ SISTEMA OPERACIONAL Y TESTEADO
✅ PRIMERA OPERACIÓN EXITOSA
✅ LISTO PARA ESCALAR

PRÓXIMO PASO: Ejecutar con dinero real siguiendo plan de escalado
```

---

**Versión:** 1.0  
**Última actualización:** 2025-10-24  
**Estado:** ✅ Verificación completa exitosa

**Cuando completes este checklist con ✅ en todo, estás listo para operar.**
