# 🆘 SOLUCIÓN DE PROBLEMAS - FIX DE ACTIVOS

## Síntomas y Soluciones Rápidas

---

## ❌ SÍNTOMA 1: "No se encuentran activos" (Forex: None, OTC: None)

### Logs que verías:
```
[MONITOR] ✅ STARTUP COMPLETE - Detected working assets:
           Forex: None
           OTC: None
[MONITOR] ⚠️ No assets with data found! Check WebSocket connection.
```

### 🔍 Causas posibles:

1. **Chrome no está abierto**
   ```powershell
   # Verificar si Chrome está corriendo
   Get-Process chrome
   
   # Si no está, abrir:
   chrome.exe --remote-debugging-port=9222 https://qxbroker.com/es/demo-trade
   ```

2. **Chrome está abierto pero en la URL equivocada**
   ```
   ❌ Equivocado: about:blank, google.com
   ✅ Correcto: qxbroker.com/es/demo-trade
   ```

3. **No hay datos llegando del WebSocket**
   ```
   Para verificar:
   1. Abre Chrome con Quotex
   2. Presiona F12 (DevTools)
   3. Ve a Network → WS (WebSocket)
   4. Deberías ver conexión activa
   5. Si no, probablemente sea un problema de conexión a internet
   ```

### ✅ Solución:

```powershell
# Paso 1: Cerrar todas las ventanas de Chrome
Stop-Process -Name chrome -Force

# Paso 2: Esperar 3 segundos
Start-Sleep -Seconds 3

# Paso 3: Abrir Chrome correctamente
& "C:\Program Files\Google\Chrome\Application\chrome.exe" `
  --remote-debugging-port=9222 `
  https://qxbroker.com/es/demo-trade

# Paso 4: Esperar a que Quotex cargue completamente (30 segundos)
Start-Sleep -Seconds 30

# Paso 5: Reiniciar el bot
python run_bot.py
```

---

## ❌ SÍNTOMA 2: Startup se queda en "0 forex + 0 OTC assets" (No progresa)

### Logs que verías:
```
[MONITOR] Startup detection: Found 0 forex + 0 OTC assets with data (5s)
[MONITOR] Startup detection: Found 0 forex + 0 OTC assets with data (10s)
[MONITOR] Startup detection: Found 0 forex + 0 OTC assets with data (15s)
```

### 🔍 Causas:

La mayoría de veces es porque **Quotex está parado en una pantalla de carga**.

### ✅ Soluciones:

**Opción A: Forzar recarga de Quotex**
```powershell
# 1. Presiona F5 en Chrome (o Ctrl+R)
# 2. Espera a que Quotex cargue completamente
# 3. Navega a algún activo (ej: USD/BRL)
# 4. Luego reinicia el bot
```

**Opción B: Verificar conexión a WebSocket**
```
1. Abre Chrome
2. Presiona F12 (DevTools)
3. Ve a Network tab
4. Filtra por "ws:" (WebSocket)
5. Deberías ver una conexión activa con estado "101 Switching Protocols"
6. Si no ves, hay problema de conexión
```

**Opción C: Reducir tiempo de startup**
```python
# En real_time_monitor.py, línea 99, cambia:
startup_phase_duration = 15  # Cambiar a:
startup_phase_duration = 5   # Detectar más rápido
```

---

## ❌ SÍNTOMA 3: Solo detecta 1 activo, quiero más

### Logs que verías:
```
[MONITOR] ✅ STARTUP COMPLETE - Detected working assets:
           Forex: None
           OTC: {'NZDCAD_otc'}
```

### 🔍 Por qué ocurre:

Quotex solo envía datos del **activo visible en el gráfico**. WebSocket es específico del activo.

### ✅ Soluciones:

**Opción A: Cambiar de activo manualmente**
```
1. En Quotex, haz clic en el activo actual (en el gráfico)
2. Selecciona otro activo de la lista (ej: USD/BRL)
3. El WebSocket empezará a enviar datos de ese activo
4. Reinicia el bot o espera al siguiente startup
```

**Opción B: Crear perfil con múltiples activos activos**
```
1. En Quotex, abre múltiples tabs o ventanas
2. Cada una mostrando un activo diferente
3. El bot conectará a una y monitoreará ese activo
```

**Opción C: Limitar lista de activos a solo los disponibles**
```json
// En config.json, edita a:
{
  "assets": [
    "NZDCAD_otc",
    "USD/BRL (OTC)",
    "USD/BDT (OTC)"
  ]
}
```

**Opción D: Esperar a que Quotex agregue datos**
```
- A veces Quotex tarda en estar completamente listo
- El bot detectará nuevos activos en la siguiente fase de startup (cada 15 seg)
- Paciencia 😊
```

---

## ❌ SÍNTOMA 4: Aún veo muchos warnings de "Could not get price"

### Logs que verías:
```
⚠️ Could not get price for EUR/USD - using None (will retry)
⚠️ Could not get price for Bitcoin (OTC) - using None (will retry)
⚠️ Could not get price for Ethereum (OTC) - using None (will retry)
```

### 🔍 Causas:

Probablemente estés viendo logs **anteriores al startup completarse**.

### ✅ Soluciones:

**Opción A: Esperar a que startup se complete**
```
- El startup dura 15 segundos
- Después, los warnings deberían desaparecer
- Si continúan después de 15s, hay problema
```

**Opción B: Verificar que sea fase de startup**
```
Busca en logs:
[MONITOR] STARTUP PHASE

Si ves eso, espera 15 segundos más.
```

**Opción C: Si warnings continúan después de 15s**
```powershell
# Ejecutar verificación
powershell -ExecutionPolicy Bypass -File VERIFY_FIX_WORKING.ps1

# Si muestra que todo está bien, los warnings se pueden ignorar
# Si no, revisar los pasos anteriores
```

---

## ❌ SÍNTOMA 5: Bot se congela durante startup

### Logs que verías:
```
[MONITOR] Startup detection: Found 0 forex + 0 OTC assets with data (5s)
[MONITOR] Startup detection: Found 0 forex + 0 OTC assets with data (10s)
... nada más ...
```

### 🔍 Causas:

Bot está bloqueado esperando datos de Chrome/WebSocket.

### ✅ Soluciones:

**Opción A: Reducir tiempo de espera**
```python
# En real_time_monitor.py, línea 99:
startup_phase_duration = 15  # Cambiar a:
startup_phase_duration = 5   # Más corto
```

**Opción B: Forzar reinicio**
```powershell
# En PowerShell:
Stop-Process -Name python -Force

# Esperar 5 segundos
Start-Sleep -Seconds 5

# Reiniciar bot
python run_bot.py
```

**Opción C: Verificar conexión a Chrome**
```powershell
# Verificar que puerto 9222 está abierto
Get-NetTCPConnection -LocalPort 9222 -ErrorAction SilentlyContinue

# Si no sale nada, Chrome no está en debugging
```

---

## ❌ SÍNTOMA 6: Port 5000 ya está en uso

### Logs que verías:
```
ERROR: Address already in use
Address already in use (:5000)
```

### ✅ Solución:

```powershell
# Opción A: Matar proceso en puerto 5000
Stop-Process -Name python -Force

# Esperar un poco
Start-Sleep -Seconds 3

# Reintentar
python run_bot.py
```

O editar `config.json`:
```json
{
  "web_server": {
    "host": "127.0.0.1",
    "port": 5001  // Cambiar de 5000 a 5001
  }
}
```

---

## ✅ VERIFICACIÓN RÁPIDA

Ejecuta esto para verificar todo:

```powershell
powershell -ExecutionPolicy Bypass -File VERIFY_FIX_WORKING.ps1
```

Debería mostrar:
```
✅ [1/5] Log encontrado
✅ [2/5] Startup phase detectado
✅ [3/5] Startup completado
✅ [4/5] Precios siendo recibidos
✅ [5/5] No hay warnings recientes
```

---

## 📞 ÚLTIMA OPCIÓN: Reset Completo

Si nada funciona, hacer reset completo:

```powershell
# 1. Cerrar todo
Stop-Process -Name python -Force
Stop-Process -Name chrome -Force

# 2. Esperar
Start-Sleep -Seconds 5

# 3. Limpiar logs
Remove-Item "bot_output.log" -Force -ErrorAction SilentlyContinue

# 4. Abrir Chrome fresco
& "C:\Program Files\Google\Chrome\Application\chrome.exe" `
  --remote-debugging-port=9222 `
  https://qxbroker.com/es/demo-trade

# 5. Esperar 30 segundos a que Quotex cargue

# 6. Iniciar bot
python run_bot.py
```

---

## 🆘 Si aún tienes problemas:

1. **Revisa los logs completos**:
   ```powershell
   Get-Content "bot_output.log" -Tail 50
   ```

2. **Busca mensajes de error específicos**:
   ```powershell
   Select-String "ERROR|FAIL|Exception" "bot_output.log"
   ```

3. **Verifica conexión Chrome**:
   ```powershell
   (Get-Process chrome).Count  # Debería ser > 0
   Get-NetTCPConnection -LocalPort 9222
   ```

4. **Reinicia tu máquina** (ultima opción):
   ```powershell
   Restart-Computer
   ```

---

## 📝 Resumen de troubleshooting

| Síntoma | Causa Probable | Solución Rápida |
|---------|---|---|
| No se encuentran activos | Chrome no en Quotex | Abre Chrome con Quotex |
| Solo 1 activo detectado | Normal | Cambiar activo en Quotex manualmente |
| Warnings continuo | En startup | Espera 15 segundos |
| Bot congelado | Esperando datos | Reduce startup_phase_duration a 5 |
| Port 5000 en uso | Proceso anterior vivo | Stop-Process -Name python |
| Señales no se generan | Esperar más tiempo | Sistema lento, espera 2-3 minutos |

---

**¡Esperamos haber resuelto tu problema! 🚀**

Si necesitas más ayuda, revisa los documentación en:
- `FIX_ASSET_DETECTION.md`
- `ASSET_FIX_VISUAL_GUIDE.md`
- `IMPLEMENTATION_SUMMARY.txt`