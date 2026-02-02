# 🔧 Fix: Chrome Connection Timeout (2025-10-24)

## ❌ PROBLEMA

El bot se quedaba congelado en la línea:
```
[INFO] ⏳ Intentando conectar a Chrome en puerto 9222...
[WAIT] Esperando que Chrome esté disponible...
```

**Causa raíz:** `connect_over_cdp()` no tenía timeout, se bloqueaba indefinidamente esperando respuesta de Chrome.

## ✅ SOLUCION

### Cambio en `broker_capture.py` (línea 80-84)

**ANTES:**
```python
self.browser = await self.playwright.chromium.connect_over_cdp('http://localhost:9222')
```

**DESPUÉS:**
```python
# Agregar timeout de 3 segundos para evitar bloqueos indefinidos
self.browser = await asyncio.wait_for(
    self.playwright.chromium.connect_over_cdp('http://localhost:9222'),
    timeout=3.0
)
```

## 🎯 RESULTADO

- ✅ El bot ahora reintentar cada 3 segundos en lugar de bloquearse
- ✅ Muestra progreso: "Intento X/15 (Xs)"
- ✅ Después de 15 intentos (45 segundos), pasa a modo FALLBACK
- ✅ Mensajes más claros y útiles

## 🚀 COMO USAR

### Opción 1: AUTOMATICO (Recomendado)
```powershell
powershell -ExecutionPolicy Bypass -File run_bot_simple.ps1
```

Este script:
1. ✅ Verifica si Chrome está corriendo
2. ✅ Si no, lo inicia automáticamente en puerto 9222
3. ✅ Navega a quotex.com
4. ✅ Inicia el bot
5. ✅ Muestra progreso en tiempo real

### Opción 2: MANUAL
```powershell
# Ventana 1: Iniciar Chrome
chrome.exe --remote-debugging-port=9222

# Ventana 2: Iniciar bot (después de 5 segundos)
python main.py
```

### Opción 3: VERIFICAR ESTADO
```powershell
# Ver si Chrome está listo
powershell -ExecutionPolicy Bypass -File check_chrome_ready.ps1

# Si está listo, inicia el bot
python main.py
```

## 📋 FLUJO DE INICIO MEJORADO

```
[Usuario ejecuta] run_bot_simple.ps1
        ↓
[Script verifica] Chrome en ejecución
        ↓
[Si NO está] Inicia Chrome automáticamente
        ↓
[Script espera] 5 segundos para que Chrome se abra
        ↓
[Script inicia] python main.py
        ↓
[main.py crea] TradingBot
        ↓
[TradingBot llama] broker.start()
        ↓
[broker_capture intenta] connect_over_cdp() CON TIMEOUT de 3s
        ↓
[15 intentos x 3s] = 45 segundos máximo de espera
        ↓
[Si conecta] ✅ DATOS REALES
[Si no conecta] ⚠️ MODO FALLBACK (datos simulados)
```

## 📊 COMPARATIVA

| Aspecto | Antes | Después |
|---------|-------|---------|
| Bloqueo | Indefinido | Máx 45s |
| Reintentos | 0 (bloqueado) | 15 × 3s |
| Mensaje de progreso | Ninguno | "Intento X/15" |
| Fallback timeout | N/A | Automático |
| Usabilidad | Mala | Excelente |

## 🔍 ARCHIVOS NUEVOS CREADOS

1. **run_bot_simple.ps1** - Script único que hace TODO
2. **check_chrome_ready.ps1** - Verifica que Chrome esté listo
3. **COMO_INICIAR_EL_BOT.txt** - Guía completa
4. **INICIO_RAPIDO_AHORA.txt** - Guía súper corta
5. **FIX_CHROME_TIMEOUT.md** - Este archivo

## ✅ VALIDACION

Para verificar que todo funciona:

```bash
# Opción 1: Script automático (RECOMENDADO)
powershell -ExecutionPolicy Bypass -File run_bot_simple.ps1

# Opción 2: Verificar estado de Chrome
powershell -ExecutionPolicy Bypass -File check_chrome_ready.ps1

# Opción 3: Tests automatizados
python quick_verify_fixes.py
```

## 🎓 APRENDIZAJE

**Lección:** Siempre agregar timeouts a operaciones de red/conexión asincrónicas para evitar bloqueos indefinidos.

```python
# ❌ MALO: Sin timeout
connection = await connect_to_resource()

# ✅ BUENO: Con timeout
connection = await asyncio.wait_for(
    connect_to_resource(),
    timeout=5.0
)
```

## 📝 NOTAS

- El timeout de 3 segundos es adecuado para conexiones locales a Chrome
- Si tu PC es muy lenta, puedes aumentar a 5.0 segundos
- Los 15 intentos (45 segundos) dan tiempo suficiente para que Chrome se abra
- El modo FALLBACK permite que el bot siga funcionando sin datos reales

## 🚀 SIGUIENTE PASO

```powershell
# Copia y pega ESTO:
powershell -ExecutionPolicy Bypass -File run_bot_simple.ps1
```

¡Listo! El bot debería iniciar sin problemas.