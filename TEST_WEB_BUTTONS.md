# Testing Web Interface Buttons

## ✅ Quick Test Guide

### 1. Verificar Dashboard Cargue
```
Abre: http://127.0.0.1:5000
Espera por el dashboard PRO con 6 tarjetas de modo
```

### 2. Test Botones - Modo Agresivo
```
Haz clic en tarjeta "⚡ Aggressive Mode"
Presiona "Start Aggressive Mode"
Esperado: Notificación verde "✅ Aggressive mode activated!"
En logs: [MODE] Switched to aggressive (AUTO) mode
```

### 3. Test Botones - Modo Conservador  
```
Haz clic en tarjeta "🛡️ Conservative Mode"
Presiona "Start Conservative Mode"
Esperado: Notificación verde "✅ Conservative mode activated!"
En logs: [MODE] Switched to conservative (SEMI_AUTO) mode
```

### 4. Test Botones - Modo Aprendizaje
```
Haz clic en tarjeta "🧠 Learning Mode"
Presiona "Start Learning Mode"
Esperado: Notificación verde "✅ Learning mode activated!"
En logs: [MODE] Switched to learning (MONITOR) mode
```

### 5. Test Stop Button
```
Presiona "Stop" en cualquier modo
Esperado: Notificación verde "✅ Bot stopped!"
En logs: [MODE] Bot stopped via API
```

### 6. Test Configuración Avanzada
```
Haz clic en tarjeta "🎯 Advanced"
Ajusta "Min Confidence" a 60
Ajusta "Target Win Rate (%)" a 70
Presiona "Apply Settings"
Esperado: Notificación verde "✅ Settings applied!"
En logs: [SETTINGS] Applied: min_confidence=60%, target_win_rate=70%
```

### 7. Test Reset Defaults
```
En tarjeta "Advanced"
Presiona "Reset to Defaults"
Confirma en popup
Esperado: Página recarga, notificación "✅ Settings reset to defaults!"
```

## 🔍 Verify API Endpoints

### Test /api/mode - Start Mode
```bash
curl -X POST http://127.0.0.1:5000/api/mode \
  -H "Content-Type: application/json" \
  -d '{"mode":"aggressive","action":"start"}'

# Esperado:
# {"status":"success","message":"aggressive mode activated"}
```

### Test /api/mode - Stop
```bash
curl -X POST http://127.0.0.1:5000/api/mode \
  -H "Content-Type: application/json" \
  -d '{"action":"stop"}'

# Esperado:
# {"status":"success","message":"Bot stopped"}
```

### Test /api/settings - Apply
```bash
curl -X POST http://127.0.0.1:5000/api/settings \
  -H "Content-Type: application/json" \
  -d '{"min_confidence":55,"target_win_rate":68}'

# Esperado:
# {"status":"success","message":"Settings applied"}
```

### Test /api/settings - Reset
```bash
curl -X POST http://127.0.0.1:5000/api/settings \
  -H "Content-Type: application/json" \
  -d '{"reset":true}'

# Esperado:
# {"status":"success","message":"Settings reset to defaults"}
```

## 📊 Monitor de Operaciones

### Logs a Buscar
```
[MODE] Switched to aggressive (AUTO) mode       ✓ Agresivo activado
[MODE] Switched to conservative (SEMI_AUTO)    ✓ Conservador activado
[MODE] Switched to learning (MONITOR)          ✓ Aprendizaje activado
[MODE] Bot stopped via API                      ✓ Bot detenido
[SETTINGS] Applied: min_confidence=%            ✓ Configuración aplicada
```

### Estado del Bot en Vivo
```
El bot debe:
- Cambiar bot.running a True cuando se activa modo
- Cambiar bot.running a False cuando se detiene
- Ejecutar operaciones según el modo seleccionado
- Mostrar señales en tiempo real
```

## 🎯 Flujo Completo de Prueba

1. Abre dashboard → Verifica carga correcta
2. Inicia modo Agresivo → Verifica log y notificación
3. Abre inspector (F12) → Ve solicitudes POST a /api/mode
4. Verifica señales se generan → Busca [SIGNAL-GEN] en logs
5. Detiene bot → Verifica [MODE] Bot stopped
6. Inicia modo Conservador → Similar al paso 2
7. Aplica configuración → Verifica en logs
8. Resetea → Confirma reinicio de valores

## ✅ Checklist Final

- [ ] Dashboard carga sin errores (200 OK)
- [ ] Notificaciones aparecen y desaparecen
- [ ] API endpoints responden correctamente
- [ ] Logs muestran cambios de modo
- [ ] Bot.running actualiza correctamente
- [ ] Señales se generan en modo AUTO/SEMI_AUTO
- [ ] Modo MONITOR solo monitorea sin ejecutar
- [ ] Stop detiene operaciones inmediatamente
- [ ] Settings se aplican correctamente
- [ ] Reset restaura valores por defecto

## 🚀 Status Esperado Después de Pruebas

```
✅ Dashboard PRO activo con todos los modos visibles
✅ Botones responden instantáneamente
✅ Notificaciones visuales funcionales
✅ API endpoints validados
✅ Bot puede operar en 3 modos diferentes
✅ Configuración ajustable desde la web
✅ Detención segura de operaciones
✅ Logs muestran todas las operaciones
```
