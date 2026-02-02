# 🚀 INSTRUCCIONES INMEDIATAS - Haz ESTO AHORA

## ⏱️ Tiempo estimado: 5 minutos

---

## PASO 1: DETENER EL BOT ACTUAL
**Duración: 30 segundos**

```
En la terminal donde corre el bot:
Presiona: Ctrl + C

Espera a que se detenga completamente (2-3 segundos)
Verás: (venv) C:\Users\usuario\Documents\2>
```

✅ HECHO - Bot detenido

---

## PASO 2: REINICIAR CON LOS CAMBIOS
**Duración: 10 segundos**

```
En la misma terminal, ejecuta:
python main.py

Verás empezar los logs...
```

✅ HECHO - Bot reiniciado

---

## PASO 3: ESPERAR A QUE CARGUE COMPLETAMENTE
**Duración: 30 segundos**

Espera a ver en logs:
```
[OK] BOT STARTED SUCCESSFULLY
[ASSETS] Monitoring assets: X assets
[STEALTH] ✅ Data interception: ACTIVE
```

✅ HECHO - Bot listo

---

## PASO 4: ABRIR DASHBOARD EN NAVEGADOR
**Duración: 10 segundos**

```
Abre navegador (Chrome, Firefox, Edge)
Ve a: http://localhost:5000
```

Debería cargar el dashboard.

✅ HECHO - Dashboard abierto

---

## PASO 5: ESPERAR A NUEVA SEÑAL
**Duración: 1-2 minutos**

```
En dashboard:
- Espera a que aparezca una nueva señal
- Observa la tabla "Señales Recientes"
```

Mientras esperas, regresa a los logs (terminal).

✅ HECHO - Señal generada

---

## PASO 6: REVISAR LOGS EN TERMINAL
**Duración: 30 segundos**

En los logs de la terminal, busca **UNO** de estos mensajes:

### OPCIÓN A: ✅ EXCELENTE - Datos REALES (busca esta)
```
✅ [WS-REAL] Datos WebSocket en tiempo real para USD/PHP (OTC)
```

Si ves esto:
```
🎉 ¡PERFECTO!
El problema ESTÁ ARREGLADO
El sistema usa datos REALES
```

👉 Ve al **FINAL DE ESTE DOCUMENTO**

---

### OPCIÓN B: ⚠️ DEBUG - Cache vacío
```
ℹ️  [DEBUG-WS] Buscando 'USD/PHP (OTC)' en 10 variantes:
   - USD/PHP_OTC
   - USD/PHP (OTC)
   - ...

ℹ️  [DEBUG-WS] Activos REALMENTE en cache: [BTC/USD, EUR/USD, ...]
```

Si ves esto:
```
El cache del WebSocket está vacío
Pero tenemos mejor información para debuggear
```

👉 Comparte esta parte del log

---

### OPCIÓN C: ❌ FALLBACK - Está usando simulados
```
🚨 [CRÍTICO] ¡¡¡USANDO DATOS SIMULADOS PARA USD/PHP (OTC)!!!
```

Si ves esto:
```
Aún hay un problema
Necesitamos investigar más
```

👉 Comparte los logs ANTES de este mensaje

---

## PASO 7: COMPARAR CON QUOTEX
**Duración: 1 minuto**

```
1. Espera 1 minuto (duración de la vela)
2. Mira la señal en el dashboard:
   - RESULTADO: ¿WIN o LOSS?
   - GANANCIA: ¿Número positivo o negativo?

3. Abre Quotex en la otra pestaña
   - ¿Dice ganancia o pérdida?

4. Compara:
   Dashboard WIN = Quotex ganancia ✅ CORRECTO
   Dashboard LOSS = Quotex pérdida ✅ CORRECTO
   Dashboard WIN = Quotex pérdida ❌ INVERTIDO
```

---

## ✅ SI VES "✅ [WS-REAL]" (ÉXITO)

Felicitaciones, el problema está **100% ARREGLADO** ✅

### Qué significa:
```
✓ Sistema usa datos REALES del WebSocket
✓ Resultados serán CORRECTOS
✓ Ganancias = Ganancias en dashboard
✓ Pérdidas = Pérdidas en dashboard
```

### Qué hacer:
```
1. Verifica una operación más para confirmación
2. El bot está completamente operacional
3. Próxima: Acumular datos para Modo Estricto
   (Se activa después de 200+ señales con WR > 58%)
```

---

## ⚠️ SI NO VES "✅ [WS-REAL]"

### Opción A: Ves "🚨 [CRÍTICO]"
```
El WebSocket tiene un problema
Próximo paso: Ejecutar diagnóstico
```

Ejecuta esto en NUEVA terminal:
```bash
python diagnose_websocket_real_issue.py
```

Comparte la salida.

---

### Opción B: Ves "ℹ️  [DEBUG-WS] Activos en cache: []"
```
Cache está vacío
Significa que WebSocket recibe frames
Pero no los procesa correctamente
```

Próximo paso: Verificar que:
1. ¿Quotex en navegador muestra gráficos actualizándose?
2. ¿El gráfico muestra velas nuevas cada minuto?
3. ¿El navegador está conectado a Quotex?

---

## 📝 INFORMACIÓN IMPORTANTE

### Timeframe mostrado en dashboard
Después del fix anterior, el dashboard muestra:
```
TIPO: call (1m)
      ^    ^
      |    └─ Timeframe: 1 minuto
      └─ Dirección: call (subida) o put (bajada)
```

Ahora también agregamos el TIMEFRAME en los anteriores arreglos.

### Estricto Mode
Después de 200+ señales con WR > 58%, verás:
```
🎉 ¡Modo Rentabilidad Activado! 🎉
El modelo de ML se considera maduro.
Aplicando filtros más estrictos.
```

Esto es NORMAL y DESEABLE.

---

## 🎯 RESUMEN DE CAMBIOS

```
Cambio 1: Activar strict_mode para mejor precisión
Cambio 2: Mejorar búsqueda de datos (10 variantes)
Cambio 3: Agregar logs de debug detallados
Cambio 4: Mostrar timeframe en dashboard (arreglo anterior)

RESULTADO ESPERADO:
✅ Dashboard muestra datos CORRECTOS
✅ Ganancias/pérdidas coinciden con Quotex
✅ Sistema completamente operacional
```

---

## 🔄 FLUJO COMPLETO

```
Terminal 1: Bot corre
│
├─ Genera señal
│  └─ Busca datos en WebSocket (10 variantes)
│     ├─ Si encuentra: Datos REALES ✅
│     └─ Si no: Fallback a API/Simulados
│
└─ Evalúa resultado después de 1 minuto
   └─ Compara Entry vs Exit
      └─ Calcula WIN/LOSS
         └─ Envía a dashboard

Terminal 2: Abres navegador
│
└─ http://localhost:5000
   └─ Dashboard muestra resultado
      └─ Tabla se actualiza automáticamente
         └─ Coincide con Quotex ✅
```

---

## 📊 CHECKLIST FINAL

```
Antes de empezar:
☐ Bot detenido (Ctrl+C)
☐ Terminal lista

Durante:
☐ Ejecuté: python main.py
☐ Abrí: http://localhost:5000
☐ Esperé a nueva señal
☐ Busqué en logs: "✅ [WS-REAL]" o "🚨 [CRÍTICO]"
☐ Comparé resultado con Quotex

Resultado:
☐ Si ves "✅ [WS-REAL]": ARREGLADO ✅
☐ Si ves "🚨 [CRÍTICO]": Comparte logs
☐ Si ves "ℹ️  Debug": Verifica navegador
```

---

## ⏱️ TIEMPO TOTAL: 5 MINUTOS

```
Paso 1: Detener bot ......... 30 seg
Paso 2: Reiniciar ........... 10 seg
Paso 3: Cargar .............. 30 seg
Paso 4: Abrir navegador ...... 10 seg
Paso 5: Esperar señal ....... 2 min
Paso 6: Revisar logs ........ 30 seg
────────────────────────────
TOTAL .................... 5 min
```

---

## 🎯 RESULTADO ESPERADO

### En Dashboard:
```
HORA | ACTIVO | TIPO | RESULTADO | CONFIANZA | GANANCIA
2:26 | USD/ARS| call | WIN       | 80%       | +1.95
     |        | (1m) |           |           |
```

### En Logs:
```
✅ [WS-REAL] Datos WebSocket en tiempo real para USD/ARS (45 velas)
2025-10-22 14:26:04 - INFO - Signal saved: USD/ARS CALL at 1m
127.0.0.1 - - [22/Oct/2025 14:26:04] "POST /api/signal HTTP/1.1" 200
✅ Señal enviada a interfaz web: CALL

[Esperar 1 minuto]

2025-10-22 14:27:04 - INFO - Signal 1 updated: win (profit: +1.95)
🔺 Ganancia registrada en USD/ARS.
👍 Nivel de riesgo para USD/ARS aumentado a: 2
```

### En Quotex:
```
✓ Operación cerrada: WIN +1.95$
```

---

## 🚀 ¡COMIENZA AHORA!

### PASO 1 INMEDIATO:
```
Ve a la terminal del bot
Presiona: Ctrl + C
```

¡Adelante! 🚀
