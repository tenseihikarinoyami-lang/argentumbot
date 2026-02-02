# Trading Bot para Opciones Binarias

Sistema de análisis técnico y machine learning para generar señales de trading en Pocket Option y Quotex.

## Características

- 📊 Análisis en tiempo real de gráficos desde el navegador
- 🤖 Múltiples indicadores técnicos (RSI, MACD, Bollinger Bands, EMA, Stochastic)
- 🧠 Sistema de aprendizaje automático que mejora con cada señal
- 💾 Base de datos para tracking de señales y resultados
- ⏱️ Señales para timeframes de 1 y 5 minutos
- 📈 Evaluación automática de precisión (Win/Loss/Draw)

## Instalación

```bash
pip install -r requirements.txt
playwright install chromium
```

## Uso

1. Configurar credenciales en `config.json`
2. Ejecutar el bot:
```bash
python main.py
```

3. Abrir interfaz web en `http://localhost:5000`

## Estructura del Proyecto

- `main.py` - Aplicación principal
- `broker_capture.py` - Captura de datos del navegador
- `indicators.py` - Indicadores técnicos
- `signal_generator.py` - Generador de señales
- `ml_model.py` - Modelo de machine learning
- `database.py` - Gestión de base de datos
- `web_interface.py` - API y interfaz web

## Advertencia

Este software es solo para propósitos educativos. El trading de opciones binarias conlleva riesgos significativos.
