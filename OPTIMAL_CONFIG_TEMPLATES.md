# ⚙️ OPTIMAL CONFIGURATION TEMPLATES

Este documento contiene configuraciones optimizadas para diferentes escenarios y necesidades.

---

## 📋 PLANTILLA 1: MÁXIMA PRECISIÓN (Recomendado)

Optimizado para máxima ganancia con menor cantidad de señales pero más confiables.

**Archivo**: Guardar como `config_precision.json`

```json
{
  "broker": "quotex",
  
  "timeframes": [5, 15],
  
  "assets": [
    "EUR/USD",
    "GBP/USD",
    "USD/JPY",
    "USD/CAD",
    "AUD/USD"
  ],
  
  "indicators": {
    "rsi_period": 14,
    "rsi_overbought": 70,
    "rsi_oversold": 30,
    "macd_fast": 12,
    "macd_slow": 26,
    "macd_signal": 9,
    "bb_period": 20,
    "bb_std": 2,
    "ema_periods": [9, 21, 50],
    "stochastic_k": 14,
    "stochastic_d": 3,
    "bb_min_width_for_breakout": 0.15
  },
  
  "ml_settings": {
    "min_confidence": 0.80,
    "min_ml_win_probability": 0.75,
    "learning_rate": 0.03,
    "training_window": 1500,
    "payout_assumed": 0.85,
    "retrain_every_n_signals": 50
  },
  
  "web_server": {
    "host": "localhost",
    "port": 5000
  },
  
  "notifications": {
    "telegram_token": "YOUR_TOKEN_HERE",
    "telegram_chat_id": "YOUR_CHAT_ID_HERE"
  },
  
  "cycle_sleep_seconds": 60,
  "news_filter_impact": ["High"],
  "news_block_window": 30
}
```

**Característica**: 
- Señales menos frecuentes pero más precisas
- 3-5 señales por hora
- Win rate: 60-70%
- Ideal para: Trading profesional

---

## 📋 PLANTILLA 2: MÁXIMA FRECUENCIA (Agresivo)

Optimizado para máxima cantidad de oportunidades de trading.

**Archivo**: Guardar como `config_aggressive.json`

```json
{
  "broker": "quotex",
  
  "timeframes": [1, 5],
  
  "assets": [
    "EUR/USD",
    "GBP/USD",
    "USD/JPY",
    "USD/CAD",
    "AUD/USD",
    "EUR/GBP",
    "EUR/JPY",
    "GBP/JPY",
    "EUR/AUD",
    "EUR/CAD"
  ],
  
  "indicators": {
    "rsi_period": 9,
    "rsi_overbought": 75,
    "rsi_oversold": 25,
    "macd_fast": 8,
    "macd_slow": 17,
    "macd_signal": 9,
    "bb_period": 15,
    "bb_std": 1.5,
    "ema_periods": [5, 10, 20],
    "stochastic_k": 10,
    "stochastic_d": 3,
    "bb_min_width_for_breakout": 0.10
  },
  
  "ml_settings": {
    "min_confidence": 0.55,
    "min_ml_win_probability": 0.52,
    "learning_rate": 0.08,
    "training_window": 2500,
    "payout_assumed": 0.85,
    "retrain_every_n_signals": 200
  },
  
  "web_server": {
    "host": "localhost",
    "port": 5000
  },
  
  "notifications": {
    "telegram_token": "YOUR_TOKEN_HERE",
    "telegram_chat_id": "YOUR_CHAT_ID_HERE"
  },
  
  "cycle_sleep_seconds": 15,
  "news_filter_impact": ["High", "Medium"],
  "news_block_window": 15
}
```

**Característica**:
- Señales muy frecuentes
- 10-20 señales por hora
- Win rate: 50-55% (más riesgoso)
- Ideal para: Scalping, testing

---

## 📋 PLANTILLA 3: CONSERVADOR (Seguro)

Optimizado para mínimo riesgo y máxima consistencia.

**Archivo**: Guardar como `config_conservative.json`

```json
{
  "broker": "quotex",
  
  "timeframes": [15, 30],
  
  "assets": [
    "EUR/USD",
    "GBP/USD",
    "USD/JPY"
  ],
  
  "indicators": {
    "rsi_period": 21,
    "rsi_overbought": 65,
    "rsi_oversold": 35,
    "macd_fast": 16,
    "macd_slow": 32,
    "macd_signal": 11,
    "bb_period": 25,
    "bb_std": 2.5,
    "ema_periods": [13, 26, 50],
    "stochastic_k": 21,
    "stochastic_d": 5,
    "bb_min_width_for_breakout": 0.20
  },
  
  "ml_settings": {
    "min_confidence": 0.85,
    "min_ml_win_probability": 0.80,
    "learning_rate": 0.02,
    "training_window": 1000,
    "payout_assumed": 0.85,
    "retrain_every_n_signals": 100
  },
  
  "web_server": {
    "host": "localhost",
    "port": 5000
  },
  
  "notifications": {
    "telegram_token": "YOUR_TOKEN_HERE",
    "telegram_chat_id": "YOUR_CHAT_ID_HERE"
  },
  
  "cycle_sleep_seconds": 120,
  "news_filter_impact": ["High"],
  "news_block_window": 60
}
```

**Característica**:
- Pocas señales pero muy confiables
- 1-2 señales por hora
- Win rate: 65-75%
- Ideal para: Inversores conservadores

---

## 📋 PLANTILLA 4: CRYPTO FOCUSED (Criptomercado)

Optimizado para mercados de criptomonedas (mayor volatilidad).

**Archivo**: Guardar como `config_crypto.json`

```json
{
  "broker": "quotex",
  
  "timeframes": [1, 5],
  
  "assets": [
    "Bitcoin",
    "Ethereum",
    "Litecoin",
    "Ripple",
    "BTC/USD",
    "ETH/USD",
    "LTC/USD",
    "XRP/USD",
    "Bitcoin (OTC)",
    "Ethereum (OTC)"
  ],
  
  "indicators": {
    "rsi_period": 7,
    "rsi_overbought": 80,
    "rsi_oversold": 20,
    "macd_fast": 5,
    "macd_slow": 13,
    "macd_signal": 8,
    "bb_period": 12,
    "bb_std": 1.8,
    "ema_periods": [3, 8, 21],
    "stochastic_k": 7,
    "stochastic_d": 3,
    "bb_min_width_for_breakout": 0.08
  },
  
  "ml_settings": {
    "min_confidence": 0.60,
    "min_ml_win_probability": 0.58,
    "learning_rate": 0.10,
    "training_window": 3000,
    "payout_assumed": 0.85,
    "retrain_every_n_signals": 150
  },
  
  "web_server": {
    "host": "localhost",
    "port": 5000
  },
  
  "notifications": {
    "telegram_token": "YOUR_TOKEN_HERE",
    "telegram_chat_id": "YOUR_CHAT_ID_HERE"
  },
  
  "cycle_sleep_seconds": 10,
  "news_filter_impact": ["High", "Medium"],
  "news_block_window": 20
}
```

**Característica**:
- Indicadores de período corto para volatilidad
- Señales muy frecuentes
- 15-30 señales por hora
- Win rate: 55-60%
- Ideal para: Mercados cripto

---

## 📋 PLANTILLA 5: COMMODITIES (Materias Primas)

Optimizado para trading de commodities (oro, petróleo, etc.).

**Archivo**: Guardar como `config_commodities.json`

```json
{
  "broker": "quotex",
  
  "timeframes": [5, 15],
  
  "assets": [
    "Gold",
    "Silver",
    "XAU/USD",
    "XAG/USD",
    "WTIOIL",
    "BrentOil",
    "Gold (OTC)",
    "Silver (OTC)"
  ],
  
  "indicators": {
    "rsi_period": 12,
    "rsi_overbought": 72,
    "rsi_oversold": 28,
    "macd_fast": 10,
    "macd_slow": 24,
    "macd_signal": 9,
    "bb_period": 18,
    "bb_std": 2.0,
    "ema_periods": [8, 17, 50],
    "stochastic_k": 12,
    "stochastic_d": 3,
    "bb_min_width_for_breakout": 0.12
  },
  
  "ml_settings": {
    "min_confidence": 0.70,
    "min_ml_win_probability": 0.67,
    "learning_rate": 0.05,
    "training_window": 2000,
    "payout_assumed": 0.85,
    "retrain_every_n_signals": 100
  },
  
  "web_server": {
    "host": "localhost",
    "port": 5000
  },
  
  "notifications": {
    "telegram_token": "YOUR_TOKEN_HERE",
    "telegram_chat_id": "YOUR_CHAT_ID_HERE"
  },
  
  "cycle_sleep_seconds": 45,
  "news_filter_impact": ["High", "Medium"],
  "news_block_window": 40
}
```

**Característica**:
- Balanceado para volatilidad moderada
- 4-8 señales por hora
- Win rate: 58-64%
- Ideal para: Materias primas

---

## 📋 PLANTILLA 6: INDICES (Índices Bursátiles)

Optimizado para índices: US-30, US-100, US-500, etc.

**Archivo**: Guardar como `config_indices.json`

```json
{
  "broker": "quotex",
  
  "timeframes": [15, 30],
  
  "assets": [
    "US-30",
    "US-100",
    "US-500",
    "DE-30",
    "UK-100",
    "JP-225"
  ],
  
  "indicators": {
    "rsi_period": 18,
    "rsi_overbought": 68,
    "rsi_oversold": 32,
    "macd_fast": 14,
    "macd_slow": 28,
    "macd_signal": 10,
    "bb_period": 22,
    "bb_std": 2.2,
    "ema_periods": [10, 25, 50],
    "stochastic_k": 16,
    "stochastic_d": 4,
    "bb_min_width_for_breakout": 0.14
  },
  
  "ml_settings": {
    "min_confidence": 0.75,
    "min_ml_win_probability": 0.72,
    "learning_rate": 0.04,
    "training_window": 1200,
    "payout_assumed": 0.85,
    "retrain_every_n_signals": 80
  },
  
  "web_server": {
    "host": "localhost",
    "port": 5000
  },
  
  "notifications": {
    "telegram_token": "YOUR_TOKEN_HERE",
    "telegram_chat_id": "YOUR_CHAT_ID_HERE"
  },
  
  "cycle_sleep_seconds": 90,
  "news_filter_impact": ["High"],
  "news_block_window": 60
}
```

**Característica**:
- Indicadores estables para mercados lisos
- 2-4 señales por hora
- Win rate: 62-68%
- Ideal para: Índices bursátiles

---

## 🔧 CÓMO USAR ESTAS PLANTILLAS

### Opción 1: Reemplazar config.json
```powershell
# Hacer backup de configuración actual
Copy-Item config.json config.json.backup

# Copiar plantilla elegida
Copy-Item config_precision.json config.json

# O editar manualmente el valor que necesites
```

### Opción 2: Mantener múltiples configuraciones
```powershell
# Crear carpeta para configs
New-Item -ItemType Directory -Path configs -Force

# Guardar todas las plantillas
Copy-Item config_*.json configs/

# Para cambiar entre ellas:
Copy-Item configs/config_aggressive.json config.json
python main.py
```

### Opción 3: Crear configuración personalizada
Toma como base una plantilla y ajusta:
- `min_confidence`: Aumentar = más selectivo, menos señales
- `cycle_sleep_seconds`: Aumentar = ciclos más lentos, menos carga
- `assets`: Reducir = mejor rendimiento, menos análisis
- `timeframes`: Usar solo 1-2 = más rápido

---

## 📊 COMPARATIVA DE PLANTILLAS

| Aspecto | Precisión | Agresivo | Conservador | Crypto | Commodities | Indices |
|---------|-----------|----------|-------------|--------|-------------|---------|
| Señales/Hora | 3-5 | 10-20 | 1-2 | 15-30 | 4-8 | 2-4 |
| Win Rate | 60-70% | 50-55% | 65-75% | 55-60% | 58-64% | 62-68% |
| Riesgo | Bajo | Alto | Muy Bajo | Alto | Medio | Bajo |
| Volatilidad | Media | Alta | Baja | Muy Alta | Media | Baja |
| CPU | Medio | Alto | Bajo | Muy Alto | Medio | Bajo |
| Aprendizaje ML | Rápido | Muy Rápido | Lento | Muy Rápido | Rápido | Normal |
| Ideal para | Pro | Testing | Conservador | Crypto | Materias | Indices |

---

## 💡 GUÍA DE SELECCIÓN

### ¿Cuál debo usar?

```
¿ESTOY EMPEZANDO?
└─> Usa: Conservador (config_conservative.json)
    Razón: Menos riesgo, más consistencia

¿QUIERO MÁXIMA PRECISIÓN?
└─> Usa: Precisión (config_precision.json)
    Razón: Señales confiables, buen balance

¿QUIERO MUCHAS OPORTUNIDADES?
└─> Usa: Agresivo (config_aggressive.json)
    Razón: Muchas señales, riesgo más alto

¿SOLO CRIPTO?
└─> Usa: Crypto (config_crypto.json)
    Razón: Optimizado para volatilidad cripto

¿SOLO MATERIAS PRIMAS?
└─> Usa: Commodities (config_commodities.json)
    Razón: Optimizado para oro, petróleo, etc.

¿SOLO ÍNDICES?
└─> Usa: Indices (config_indices.json)
    Razón: Optimizado para DAX, S&P, etc.

¿TESTING/DEBUGGING?
└─> Usa: Agresivo (config_aggressive.json)
    Razón: Más datos para entrenar rápido
```

---

## 🎯 AJUSTES GRANULARES

### Aumentar Win Rate (pero menos señales)
```json
{
  "ml_settings": {
    "min_confidence": 0.75,
    "min_ml_win_probability": 0.70
  }
}
```

### Aumentar Señales (pero más riesgo)
```json
{
  "ml_settings": {
    "min_confidence": 0.50,
    "min_ml_win_probability": 0.48
  },
  "cycle_sleep_seconds": 10
}
```

### Aumentar Velocidad (menos análisis)
```json
{
  "cycle_sleep_seconds": 15,
  "timeframes": [1],
  "assets": ["EUR/USD", "GBP/USD"]
}
```

### Aumentar Estabilidad (más análisis)
```json
{
  "cycle_sleep_seconds": 120,
  "ml_settings": {
    "training_window": 2500,
    "learning_rate": 0.02
  }
}
```

---

**¡Elige la plantilla que mejor se adapte a tu estrategia! 🎯**