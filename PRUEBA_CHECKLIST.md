# Checklist Prueba: 5+ Señales con Telegram

## Antes de ejecutar

- [ ] Verificar que `config.json` tiene credenciales Telegram
- [ ] Verificar que `telegram_token` está bien configurado
- [ ] Verificar que `telegram_chat_id` está bien configurado
- [ ] Abrir Telegram y tener el chat visible
- [ ] Tener http://localhost:5000/history listo para verificar después

## Ejecución

### Opción A: Script Python (Recomendado)
```bash
python TEST_TELEGRAM_INTEGRATION.py
```

### Opción B: Batch/PowerShell
```powershell
.\START_TEST_NOW.bat
# O
python TEST_TELEGRAM_INTEGRATION.py
```

## Durante la prueba

### Fase 1: Verificación (30 segundos)
- [ ] Script verifica archivos necesarios
- [ ] Script verifica config.json
- [ ] Script verifica credenciales Telegram

**Esperado:** Todos los checks muestren `[✓]` o `[OK]`

### Fase 2: Inicialización bot (15 segundos)
- [ ] Bot inicia en background
- [ ] Monitoreo de logs comienza
- [ ] Bot se estabiliza

**Esperado:** Mensaje "[✓] Bot está corriendo y estable"

### Fase 3: Generación de señales (3-5 minutos)
- [ ] Script muestra: `[SIGNAL 1] New signal generated...`
- [ ] Script muestra: `[SIGNAL 2] New signal generated...`
- [ ] Continúa hasta `[SIGNAL 5]` (mínimo)

**Esperado:**
- Recibir notificación en Telegram de nueva señal
- Ver barra de progreso avanzar
- Contador de señales aumentar

### Fase 4: Cierre de operaciones (1-3 minutos)
- [ ] Operaciones se cierran automáticamente
- [ ] Script muestra: `[TELEGRAM 1] Resultado enviado a Telegram...`

**Esperado:**
- Recibir notificación en Telegram del resultado (WIN/LOSS)
- Ver datos de entrada, salida, ganancia/pérdida

### Fase 5: Verificación database (30 segundos)
- [ ] Script conecta a database
- [ ] Script muestra tabla de operaciones

**Esperado:**
```
┌─────────────┬──────────────┬──────────────────┬──────────────┬──────────────┐
│ Activo      │ Dirección    │ Entrada          │ Salida       │ Resultado    │
├─────────────┼──────────────┼──────────────────┼──────────────┼──────────────┤
│ EUR/USD     │ CALL         │ 1.333189         │ 1.333195     │ WIN          │
│ GBP/USD     │ PUT          │ 1.269000         │ 1.268950     │ LOSS         │
...
```

### Fase 6: Reporte final (automático)
- [ ] Resumen ejecutivo mostrado
- [ ] Estadísticas de wins/losses mostradas
- [ ] Verificación Telegram completada

**Esperado:**
```
RESUMEN EJECUTIVO
Duracion: XXX segundos
Senales generadas: 5+
Operaciones cerradas: 1+
Notificaciones Telegram: 1+

RESULTADO: PRUEBA EXITOSA
```

## Después de la prueba

### Verificación 1: Telegram
- [ ] Abrir Telegram
- [ ] Ver notificaciones de nueva señal (al menos 1)
- [ ] Ver notificaciones de resultado (al menos 1)

**Ejemplo de mensaje esperado:**
```
🚨 Nueva Señal de Trading (Óptima)
EUR/USD | 1 min
➡️ Dirección: CALL
🎯 Confianza: 75%
📥 Entrada: 1.33189
```

```
✅ GANANCIA EN OPERACIÓN
EUR/USD
📥 Entrada: 1.33189
📤 Salida: 1.33195
💰 Ganancia/Pérdida: +0.0006
```

### Verificación 2: Dashboard Web
- [ ] Abrir http://localhost:5000/history
- [ ] Ver tabla con operaciones
- [ ] Verificar que hay al menos 1 fila de datos

**Ejemplo tabla esperada:**
```
| Fecha                  | Activo    | Dirección | Entrada | Salida | Resultado | Ganancia |
|------------------------|-----------|-----------|---------|--------|-----------|----------|
| 2025-12-07 15:30:45   | EUR/USD   | CALL      | 1.3319  | 1.3320 | WIN       | +0.0006  |
```

### Verificación 3: Filtros y exportación
- [ ] Click en filtro por Activo
- [ ] Click en filtro por Resultado
- [ ] Click en botón "Descargar CSV"
- [ ] Verificar que se descargó archivo

**Archivo descargado:** `trades_history.csv`

### Verificación 4: API Endpoints
```bash
# En otra PowerShell/Terminal:
curl http://localhost:5000/api/trades_history?limit=10

# Esperado: JSON con operaciones
{
  "status": "success",
  "count": X,
  "trades": [...]
}
```

## Resultado final

### ✅ EXITO si:
- [x] Se generaron 5+ señales
- [x] Se cerraron al menos 1-2 operaciones
- [x] Se recibieron notificaciones en Telegram
- [x] Database tiene registros
- [x] Dashboard web funciona
- [x] API endpoints responden

### ⚠️ INCOMPLETO si:
- Se generaron < 5 señales pero > 0
- Se generaron operaciones pero ninguna se cerró
- No llegó nada a Telegram
- Database no tiene datos

### ❌ FALLO si:
- Bot no inicia
- No se genera ni una sola señal
- Errores críticos durante la prueba

## Solución de problemas

### Problema: Bot no inicia
```
[✗] Bot iniciado (PID: XXXX)
[ERROR] Bot terminó inesperadamente
```

**Solución:**
1. Ejecuta `python main.py` manualmente
2. Revisa errores en los logs
3. Verifica que no hay importaciones faltantes

### Problema: No se generan señales
```
Senales generadas: 0
Operaciones cerradas: 0
```

**Solución:**
1. Espera más tiempo (primera señal tarda 1-2 minutos)
2. Verifica que broker conecta (busca "Broker connected" en logs)
3. Asegúrate que hay datos de precio disponibles

### Problema: No llega nada a Telegram
```
Notificaciones Telegram: 0
[!] No se detectaron notificaciones a Telegram
```

**Solución:**
1. Verifica `telegram_token` en config.json
2. Verifica `telegram_chat_id` en config.json
3. Asegúrate que `enabled: true` en notifications
4. Crea nuevo bot en @BotFather si es necesario

### Problema: Database no tiene datos
```
[!] No hay operaciones registradas en database aun
```

**Solución:**
1. Es normal si es muy pronto
2. Espera a que operaciones se cierren (1-5 minutos)
3. Verifica que operaciones se están ejecutando (revisa logs)

## Próximos pasos después de prueba exitosa

1. **Dejar bot corriendo continuamente**
   ```bash
   python main.py
   ```

2. **Monitorear Telegram regularmente**
   - Revisar notificaciones de señales
   - Revisar resultados de operaciones

3. **Acceder a dashboard periódicamente**
   - http://localhost:5000/history
   - Revisar estadísticas
   - Descargar CSV para análisis

4. **Ajustar configuración según resultados**
   - Si win rate es bajo, revisar config.json
   - Si pocas señales, aumentar sensibilidad
   - Si muchos false positives, aumentar min_confidence

## Documentación adicional

- `FASE5_STATUS_FINAL.md` - Explicación técnica completa
- `TELEGRAM_HISTORY_FIX_NOW.txt` - Troubleshooting detallado
- `HAGO_AHORA.txt` - Guía rápida
- `CODE_PATCHES_READY_TO_PASTE.md` - Cambios implementados

---

**Tiempo total estimado:** 5-10 minutos

**Próximo paso:** Ejecuta `python TEST_TELEGRAM_INTEGRATION.py`
