# 🔐 Arquitectura de Captura de Datos Anti-Bot

## Problema Original
- ❌ Queries directas a JS del broker gatillan detección anti-bot
- ❌ Interacción manual con el navegador deja rastros
- ❌ Datos simulados con volatilidad baja = señales débiles

## Solución: Sistema de Captura PASIVA en 3 capas

```
┌─────────────────────────────────────────────────────────────────┐
│                    NAVEGADOR DEL BROKER                         │
│  (No tocamos, no queremos, no clickeamos, no hacemos nada)      │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│            CAPA 1: INTERCEPTACIÓN DE RED (PASIVA)               │
│  ✅ Playwright Route Handler (invisible a anti-bot)             │
│  ✅ Captura automaticamente TODAS las respuestas API            │
│  ✅ No interfiere con ninguna solicitud                         │
│  ✅ Funciona en background sin bloquear                         │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│        CAPA 2: ESCUCHA DE WEBSOCKET (PASIVA)                   │
│  ✅ Solo escucha frames recibidos (framereceived)               │
│  ✅ Nunca envía datos (send)                                    │
│  ✅ Nunca queryea el WebSocket                                  │
│  ✅ Captura automática de OHLC, precios, payouts               │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│         CAPA 3: SERVICIO DE DATOS DE MERCADO (MDS)              │
│  ✅ Agregación inteligente de múltiples fuentes                 │
│  ✅ Cache estratégico (60 segundos = refresco automático)       │
│  ✅ Fallback a APIs externas si no hay datos interceptados      │
│  ✅ Métricas de anti-detección                                  │
└─────────────────────────────────────────────────────────────────┘
```

## Flujo de Datos

### Escenario 1: Datos Reales Disponibles ✅
```
1. Usuario hace click en activo
2. Navegador hace requests API al broker (normal)
3. CAPA 1 intercepta la respuesta (sin tocar nada)
4. MDS extrae candles/precios/payouts
5. Análisis obtiene datos REALES sin queries
6. ✅ Sin detección anti-bot
7. ✅ Datos de máxima calidad
```

### Escenario 2: API del Broker Bloqueada ❌
```
1. Usuario hace click en activo
2. Broker bloquea requests externas (protección)
3. CAPA 2 aún puede capturar WebSocket (pasivo)
4. Si WebSocket falla, MDS usa datos cacheados
5. Si todo falla, fallback a APIs externas (Polygon, Finnhub)
6. ✅ Sistema resiliente
7. ✅ Sin pausa en análisis
```

## Ventajas de Esta Arquitectura

| Aspecto | Antes | Ahora |
|--------|-------|-------|
| **Detección Anti-Bot** | ⚠️ Alta | ✅ Nula |
| **Queries JS** | ❌ Decenas por ciclo | ✅ Cero querys al broker |
| **Volatilidad de Datos** | ❌ Débil | ✅ Real (interceptado) |
| **Rendimiento** | ⚠️ Lento (esperas) | ✅ Rápido (cache) |
| **Resiliencia** | ❌ Falla si broker bloquea | ✅ Múltiples fallbacks |
| **Señales Generadas** | ❌ Pocas/nulas | ✅ Consistentes |

## Por Qué No Gatilla Anti-Bot

### ❌ Métodos que Gatillan Detección:
- Ejecutar JS con `page.evaluate()` ← El broker lo detecta
- Hacer clicks/inputs manuales ← Deja rastro
- Patrones de queries regulares ← Los detectan
- Intervalos de tiempo perfectos ← Parece bot

### ✅ Método que NO Gatilla:
- **Playwright Route Handler**: Funciona a nivel Chromium, no JavaScript
  - El broker no lo ve (funciona antes de llegar al JS)
  - No necesita ejecutar código en la página
  - Es parte del protocolo Chrome DevTools (normal)
  
- **WebSocket Listener**: Escucha pasiva
  - Solo `framereceived` event (no sends)
  - El broker no lo distingue de un usuario viendo la página
  - No hay queries, solo consumo
  
- **Network Interception**: Nivel de protocolo HTTP/WebSocket
  - Por debajo del detector de comportamiento del broker
  - Transparente: el tráfico llega igual al broker

## Implementación

### 1. Inicializar al conectar:
```python
from market_data_service import initialize_market_data_service

# En broker_capture._start_async()
mds = initialize_market_data_service(self.page)
```

### 2. Usar al analizar:
```python
from market_data_service import get_market_data_service

# En lugar de queries:
mds = get_market_data_service()
df_candles = mds.get_candles('USD/IDR', timeframe=1)
price = mds.get_price('USD/IDR')
```

### 3. Metrics:
```python
stats = mds.get_stats()
print(f"Assets cached: {stats['cached_assets']}")
print(f"Network requests intercepted: {stats['intercepted_requests']}")
```

## Roadmap de Mejoras Futuras

1. **Database Persistente**: SQLite local para datos históricos
2. **Data Synchronization**: Sincronización entre múltiples instancias
3. **Broker Detection Bypass**: Múltiples contextos del navegador
4. **API Aggregation**: Datos de múltiples brokers simultáneamente
5. **Machine Learning**: Predicción de cuándo van a bloquear

## Monitoreo y Debugging

### Logs:
```
📡 [INTERCEPTOR] Velas capturadas: USD/IDR (123 velas)
🔊 [MDS] Usando datos de WebSocket para EUR/USD
💾 [MDS] Usando cache local para BTC/USD (edad: 15s)
```

### Anti-Bot Indicators:
- ✅ Cero queries de JavaScript = Seguro
- ✅ Datos naturales cada 1-5 segundos = Normal
- ✅ Múltiples assets en paralelo = Normal

---

**Resultado Final**: Sistema de datos de tiempo real completamente invisible al anti-bot del broker.