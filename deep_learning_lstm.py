"""
Deep Learning LSTM Module - Phase 4 Implementation
Análisis de patrones complejos en series temporales usando Redes Neuronales Recurrentes.
"""

import numpy as np
import pandas as pd
from typing import Dict, Tuple, Optional, List, Any
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras.models import Sequential, load_model
from tensorflow.keras.layers import LSTM, Dense, Dropout, RepeatVector, TimeDistributed
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.callbacks import EarlyStopping, ReduceLROnPlateau, ModelCheckpoint
from sklearn.preprocessing import MinMaxScaler
from datetime import datetime, timedelta
import json
import pickle
import sys
import os
import logging

logger = logging.getLogger(__name__)


class LSTMPricePredictor:
    """
    Predictor de precios usando LSTM (Long Short-Term Memory).
    
    Excelente para:
    - Detectar patrones complejos en series temporales
    - Capturar dependencias a largo plazo
    - Predecir próximos movimientos de precio
    
    *** CRÍTICO: Ahora con retroalimentación de datos reales de trades ***
    """
    
    def __init__(self, lookback_window: int = 60, forecast_horizon: int = 5,
                 units: int = 64, dropout_rate: float = 0.2, learning_rate: float = 0.001):
        """
        Inicializa el modelo LSTM.
        
        Args:
            lookback_window: Número de períodos históricos a usar (default 60)
            forecast_horizon: Períodos a predecir hacia adelante
            units: Número de neuronas LSTM
            dropout_rate: Tasa de dropout para regularización
            learning_rate: Tasa de aprendizaje del optimizer
        """
        self.lookback_window = lookback_window
        self.forecast_horizon = forecast_horizon
        self.units = units
        self.dropout_rate = dropout_rate
        self.learning_rate = learning_rate
        self.scaler = MinMaxScaler(feature_range=(0, 1))
        self.model: Optional[keras.Model] = None
        self.is_trained = False
        self.trade_history: List[Dict[str, Any]] = []
        self.retraining_count = 0
        self.last_retrain_datetime = None
        
    def build_model(self, input_shape: Tuple[int, int]) -> keras.Model:
        """
        Construye la arquitectura del modelo LSTM.
        
        Args:
            input_shape: (lookback_window, num_features)
            
        Returns:
            Modelo compilado Keras
        """
        model = Sequential([
            LSTM(self.units, activation='relu', input_shape=input_shape, 
                 return_sequences=True),
            Dropout(self.dropout_rate),
            LSTM(self.units // 2, activation='relu', return_sequences=False),
            Dropout(self.dropout_rate),
            Dense(32, activation='relu'),
            Dense(self.forecast_horizon)
        ])
        
        model.compile(
            optimizer=Adam(learning_rate=self.learning_rate),
            loss='mse',
            metrics=['mae']
        )
        
        self.model = model
        return model
    
    def prepare_data(self, prices: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        Prepara los datos para entrenamiento/predicción.
        
        Args:
            prices: Array 1D de precios
            
        Returns:
            (X, y) secuencias de entrenamiento
        """
        # Normalizar datos
        scaled_prices = self.scaler.fit_transform(prices.reshape(-1, 1))
        
        X, y = [], []
        for i in range(len(scaled_prices) - self.lookback_window - self.forecast_horizon + 1):
            X.append(scaled_prices[i:i + self.lookback_window])
            y.append(scaled_prices[i + self.lookback_window:i + self.lookback_window + self.forecast_horizon])
        
        return np.array(X), np.array(y)
    
    def train(self, prices: np.ndarray, epochs: int = 50, batch_size: int = 32,
              validation_split: float = 0.2, verbose: int = 1) -> Dict[str, Any]:
        """
        Entrena el modelo LSTM.
        
        Args:
            prices: Series histórica de precios
            epochs: Número de épocas de entrenamiento
            batch_size: Tamaño del batch
            validation_split: Porcentaje para validación
            verbose: Nivel de verbosidad
            
        Returns:
            Diccionario con métricas de entrenamiento
        """
        X, y = self.prepare_data(prices)
        
        if self.model is None:
            self.build_model((X.shape[1], X.shape[2]))
        
        early_stop = EarlyStopping(
            monitor='val_loss',
            patience=10,
            restore_best_weights=True
        )
        
        reduce_lr = ReduceLROnPlateau(
            monitor='val_loss',
            factor=0.5,
            patience=5,
            min_lr=0.00001,
            verbose=verbose
        )
        
        history = self.model.fit(
            X, y,
            epochs=epochs,
            batch_size=batch_size,
            validation_split=validation_split,
            callbacks=[early_stop, reduce_lr],
            verbose=verbose
        )
        
        self.is_trained = True
        
        return {
            'loss': float(history.history['loss'][-1]),
            'val_loss': float(history.history['val_loss'][-1]),
            'epochs_trained': len(history.history['loss'])
        }
    
    def predict_next(self, recent_prices: np.ndarray) -> Dict[str, Any]:
        """
        Predice los próximos movimientos de precio.
        
        Args:
            recent_prices: Últimos N precios (debe tener tamaño >= lookback_window)
            
        Returns:
            Dict con predicción y confianza
        """
        if not self.is_trained or self.model is None:
            return {'error': 'Modelo no entrenado'}
        
        if len(recent_prices) < self.lookback_window:
            return {'error': f'Se necesitan al menos {self.lookback_window} precios'}
        
        # Usar los últimos lookback_window precios
        recent_prices = recent_prices[-self.lookback_window:]
        scaled = self.scaler.transform(recent_prices.reshape(-1, 1))
        scaled = scaled.reshape(1, -1, 1)
        
        # Predicción
        prediction = self.model.predict(scaled, verbose=0)[0]
        prediction_prices = self.scaler.inverse_transform(prediction.reshape(-1, 1)).flatten()
        
        # Calcular dirección probable
        current_price = recent_prices[-1]
        next_price = prediction_prices[0]
        direction = "UP" if next_price > current_price else "DOWN"
        confidence = abs(next_price - current_price) / current_price
        
        return {
            'predicted_prices': prediction_prices.tolist(),
            'direction': direction,
            'confidence': float(confidence),
            'current_price': float(current_price),
            'next_predicted_price': float(next_price),
            'horizon': self.forecast_horizon
        }
    
    def save_model(self, filepath: str) -> bool:
        """Guarda el modelo entrenado."""
        try:
            if self.model:
                self.model.save(filepath)
                # Guardar scaler
                scaler_path = filepath.replace('.h5', '_scaler.pkl')
                with open(scaler_path, 'wb') as f:
                    pickle.dump(self.scaler, f)
                logger.info(f"Modelo LSTM guardado: {filepath}")
                return True
        except Exception as e:
            logger.error(f"Error guardando modelo LSTM: {e}")
        return False
    
    def load_model(self, filepath: str) -> bool:
        """Carga un modelo entrenado."""
        try:
            self.model = load_model(filepath)
            scaler_path = filepath.replace('.h5', '_scaler.pkl')
            with open(scaler_path, 'rb') as f:
                self.scaler = pickle.load(f)
            self.is_trained = True
            logger.info(f"Modelo LSTM cargado: {filepath}")
            return True
        except Exception as e:
            logger.error(f"Error cargando modelo LSTM: {e}")
        return False
    
    def add_trade_data(self, asset: str, entry_price: float, exit_price: float, 
                      result: str, timestamp: str) -> None:
        """
        Agrega datos de trade real al historial para retroalimentación.
        *** CRÍTICO: Esto permite al LSTM aprender de operaciones reales ***
        
        Args:
            asset: Símbolo del activo
            entry_price: Precio de entrada
            exit_price: Precio de salida
            result: 'win' o 'loss'
            timestamp: Fecha/hora del trade
        """
        self.trade_history.append({
            'asset': asset,
            'entry_price': entry_price,
            'exit_price': exit_price,
            'result': result,
            'timestamp': timestamp,
            'profit_pct': (exit_price - entry_price) / entry_price
        })
        logger.debug(f"[LSTM] Trade agregado al historial: {asset} {result} {(exit_price - entry_price) / entry_price * 100:.2f}%")
    
    def retrain_with_trade_data(self, epochs: int = 10, batch_size: int = 16) -> Dict[str, Any]:
        """
        Reentrena el modelo LSTM con datos reales de trades.
        *** CRÍTICO: Este método se llama periódicamente para mejorar predicciones ***
        
        Args:
            epochs: Épocas de reentrenamiento
            batch_size: Tamaño del batch
            
        Returns:
            Métricas de reentrenamiento
        """
        if not self.trade_history or len(self.trade_history) < 10:
            logger.warning(f"[LSTM] No hay suficientes trades para reentrenar ({len(self.trade_history)} registrados)")
            return {'status': 'insufficient_data', 'trades_recorded': len(self.trade_history)}
        
        if self.model is None:
            logger.error("[LSTM] Modelo no entrenado. Entrenar primero antes de reentrenar.")
            return {'status': 'model_not_trained'}
        
        try:
            # Extraer precios reales de los trades
            prices = []
            for trade in self.trade_history[-100:]:
                prices.extend([trade['entry_price'], trade['exit_price']])
            
            prices_array = np.array(prices)
            
            if len(prices_array) < self.lookback_window + self.forecast_horizon:
                logger.warning("[LSTM] No hay suficientes datos de precio para reentrenar")
                return {'status': 'insufficient_price_data'}
            
            # Preparar datos
            X, y = self.prepare_data(prices_array)
            
            if len(X) == 0:
                return {'status': 'no_sequences_generated'}
            
            # Reentrenar con learning rate más bajo
            reduced_lr = self.learning_rate * 0.1
            
            history = self.model.fit(
                X, y,
                epochs=epochs,
                batch_size=batch_size,
                verbose=0,
                validation_split=0.1
            )
            
            self.retraining_count += 1
            self.last_retrain_datetime = datetime.now().isoformat()
            
            result = {
                'status': 'success',
                'retraining_count': self.retraining_count,
                'loss': float(history.history['loss'][-1]),
                'val_loss': float(history.history['val_loss'][-1]),
                'trades_used': len(self.trade_history),
                'timestamp': self.last_retrain_datetime
            }
            
            logger.info(f"[LSTM] ✓ Reentrenamiento #{self.retraining_count} completado. Loss: {result['loss']:.6f}")
            return result
            
        except Exception as e:
            logger.error(f"[LSTM] Error reentrenando modelo: {e}")
            return {'status': 'error', 'error': str(e)}


class EncoderDecoderLSTM:
    """
    Arquitectura Encoder-Decoder para predicción de secuencias más robusta.
    Excelente para capturar patrones complejos en múltiples pasos temporales.
    """
    
    def __init__(self, lookback_window: int = 60, forecast_horizon: int = 5,
                 units: int = 64, dropout_rate: float = 0.2):
        """Inicializa modelo Encoder-Decoder."""
        self.lookback_window = lookback_window
        self.forecast_horizon = forecast_horizon
        self.units = units
        self.dropout_rate = dropout_rate
        self.scaler = MinMaxScaler(feature_range=(0, 1))
        self.model: Optional[keras.Model] = None
        
    def build_model(self, input_shape: Tuple[int, int]) -> keras.Model:
        """Construye arquitectura Encoder-Decoder."""
        model = Sequential([
            # Encoder
            LSTM(self.units, activation='relu', input_shape=input_shape,
                 return_sequences=False),
            RepeatVector(self.forecast_horizon),
            # Decoder
            LSTM(self.units, activation='relu', return_sequences=True),
            Dropout(self.dropout_rate),
            TimeDistributed(Dense(1))
        ])
        
        model.compile(
            optimizer=Adam(learning_rate=0.001),
            loss='mse',
            metrics=['mae']
        )
        
        self.model = model
        return model
    
    def train_and_predict(self, prices: np.ndarray, epochs: int = 30) -> Dict[str, Any]:
        """Entrena y retorna predicción."""
        # Preparar datos
        scaled = self.scaler.fit_transform(prices.reshape(-1, 1))
        
        X, y = [], []
        for i in range(len(scaled) - self.lookback_window - self.forecast_horizon + 1):
            X.append(scaled[i:i + self.lookback_window])
            y.append(scaled[i + self.lookback_window:i + self.lookback_window + self.forecast_horizon])
        
        X, y = np.array(X), np.array(y)
        
        if self.model is None:
            self.build_model((X.shape[1], X.shape[2]))
        
        # Entrenar
        self.model.fit(X, y, epochs=epochs, batch_size=32, verbose=0)
        
        # Predicción en últimos datos
        recent = scaled[-self.lookback_window:].reshape(1, -1, 1)
        prediction = self.model.predict(recent, verbose=0)
        prediction_prices = self.scaler.inverse_transform(
            prediction.reshape(-1, 1)
        ).flatten()
        
        return {
            'predicted_prices': prediction_prices.tolist(),
            'next_price': float(prediction_prices[0]),
            'current_price': float(prices[-1])
        }


LSTMPredictor = LSTMPricePredictor
