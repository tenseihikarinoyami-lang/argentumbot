"""
Phase 4 Advanced AI Engine Integration
Orquesta Deep Learning, Reinforcement Learning y análisis multi-activo.
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Any, Tuple
import logging
from datetime import datetime, timedelta
import json

from deep_learning_lstm import LSTMPricePredictor, EncoderDecoderLSTM
from reinforcement_learning_agent import QLearningAgent, PolicyGradientAgent, TradingEnvironment, TradingAction
from multi_asset_correlation import MultiAssetCorrelationAnalyzer

logger = logging.getLogger(__name__)


class Phase4AdvancedAIEngine:
    """
    Motor de IA avanzado que integra todos los componentes de Phase 4.
    
    Combina:
    1. LSTM para predicción de precios
    2. Reinforcement Learning para política óptima
    3. Análisis multi-activo para correlaciones
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Inicializa el motor avanzado de Phase 4.
        
        Args:
            config: Configuración del sistema
        """
        self.config = config
        
        # Componentes LSTM
        self.lstm_predictor = LSTMPricePredictor(
            lookback_window=config.get('lstm_lookback', 60),
            forecast_horizon=config.get('lstm_forecast', 5)
        )
        self.encoder_decoder = EncoderDecoderLSTM(
            lookback_window=config.get('lstm_lookback', 60),
            forecast_horizon=config.get('lstm_forecast', 5)
        )
        
        # Componentes RL
        self.q_learning_agent: Optional[QLearningAgent] = None
        self.policy_agent: Optional[PolicyGradientAgent] = None
        self.trading_environment: Optional[TradingEnvironment] = None
        
        # Análisis multi-activo
        self.multi_asset_analyzer = MultiAssetCorrelationAnalyzer(
            window_size=config.get('correlation_window', 60)
        )
        
        # Estado
        self.lstm_trained = False
        self.rl_trained = False
        self.asset_predictions: Dict[str, Dict[str, Any]] = {}
        self.correlations: Dict[str, Dict[str, float]] = {}
        self.last_analysis: Optional[datetime] = None
    
    # ============================================================================
    # LSTM Deep Learning Methods
    # ============================================================================
    
    def train_lstm_predictor(self, asset_prices: Dict[str, List[float]],
                            epochs: int = 50) -> Dict[str, Any]:
        """
        Entrena el modelo LSTM con datos históricos.
        
        Args:
            asset_prices: Dict con precios por activo
            epochs: Épocas de entrenamiento
            
        Returns:
            Métricas de entrenamiento
        """
        results = {}
        
        for asset, prices in asset_prices.items():
            if len(prices) < 100:  # Necesitar suficientes datos
                logger.warning(f"Insuficientes datos para {asset}: {len(prices)} precios")
                continue
            
            prices_array = np.array(prices)
            logger.info(f"Entrenando LSTM para {asset} con {len(prices)} datos")
            
            training_result = self.lstm_predictor.train(
                prices_array,
                epochs=epochs,
                batch_size=32,
                verbose=0
            )
            
            results[asset] = training_result
        
        self.lstm_trained = True
        logger.info(f"LSTM training completado: {len(results)} activos")
        return results
    
    def predict_with_lstm(self, asset: str, recent_prices: List[float]) -> Dict[str, Any]:
        """
        Predice movimiento de precio usando LSTM.
        
        Args:
            asset: Nombre del activo
            recent_prices: Últimos precios
            
        Returns:
            Predicción con confianza
        """
        if not self.lstm_trained or len(recent_prices) < self.lstm_predictor.lookback_window:
            return {'error': 'Modelo no entrenado o datos insuficientes'}
        
        prices_array = np.array(recent_prices)
        prediction = self.lstm_predictor.predict_next(prices_array)
        
        self.asset_predictions[asset] = prediction
        return prediction
    
    def ensemble_lstm_predictions(self, asset: str, recent_prices: List[float]) -> Dict[str, Any]:
        """
        Combina predicciones de LSTM y Encoder-Decoder para mayor robustez.
        
        Args:
            asset: Nombre del activo
            recent_prices: Últimos precios
            
        Returns:
            Predicción ensemble
        """
        if len(recent_prices) < 100:
            return {'error': 'Datos insuficientes'}
        
        prices_array = np.array(recent_prices)
        
        # Predicción LSTM
        lstm_pred = self.lstm_predictor.predict_next(prices_array)
        
        # Predicción Encoder-Decoder
        ed_result = self.encoder_decoder.train_and_predict(prices_array, epochs=20)
        
        # Combinar predicciones
        if 'error' not in lstm_pred and 'error' not in ed_result:
            lstm_next = lstm_pred['next_predicted_price']
            ed_next = ed_result['next_price']
            
            ensemble_next = (lstm_next + ed_next) / 2
            current = recent_prices[-1]
            
            return {
                'lstm_prediction': lstm_next,
                'encoder_decoder_prediction': ed_next,
                'ensemble_prediction': ensemble_next,
                'direction': 'UP' if ensemble_next > current else 'DOWN',
                'confidence': abs(ensemble_next - current) / current,
                'current_price': current
            }
        
        return {'error': 'Error en predicciones'}
    
    # ============================================================================
    # Reinforcement Learning Methods
    # ============================================================================
    
    def train_q_learning(self, price_data: List[float], episodes: int = 100) -> Dict[str, Any]:
        """
        Entrena el agente Q-Learning.
        
        Args:
            price_data: Serie de precios para simulación
            episodes: Número de episodios
            
        Returns:
            Métricas de entrenamiento
        """
        # Crear entorno
        self.trading_environment = TradingEnvironment(
            prices=np.array(price_data),
            initial_capital=self.config.get('trading_capital', 1000.0),
            transaction_cost=self.config.get('transaction_cost', 0.001)
        )
        
        # Crear agente
        self.q_learning_agent = QLearningAgent(
            learning_rate=self.config.get('rl_learning_rate', 0.01),
            discount_factor=self.config.get('rl_discount', 0.95)
        )
        
        # Entrenar
        training_result = self.q_learning_agent.train(
            self.trading_environment,
            episodes=episodes
        )
        
        self.rl_trained = True
        logger.info(f"Q-Learning training completado: {training_result}")
        return training_result
    
    def get_rl_action(self, state: Dict[str, float]) -> Dict[str, Any]:
        """
        Obtiene acción recomendada del agente RL.
        
        Args:
            state: Estado actual (precio, capital, etc)
            
        Returns:
            Acción recomendada
        """
        if not self.rl_trained or self.q_learning_agent is None or self.trading_environment is None:
            return {'action': 'HOLD', 'reason': 'RL agent no entrenado'}
        
        # Discretizar estado
        prices_range = (
            min(self.trading_environment.prices) * 0.95,
            max(self.trading_environment.prices) * 1.05
        )
        capital_range = (0, self.trading_environment.initial_capital * 3)
        
        state_discrete = self.q_learning_agent.discretize_state(
            state['price'],
            state['capital'],
            prices_range,
            capital_range
        )
        
        # Seleccionar acción (usar greedy, no exploratory)
        q_values = self.q_learning_agent.get_q_values(state_discrete)
        action = np.argmax(q_values)
        
        return {
            'action': TradingAction.action_to_string(action),
            'q_values': q_values.tolist(),
            'confidence': float(q_values[action] - np.mean(q_values))
        }
    
    # ============================================================================
    # Multi-Asset Correlation Methods
    # ============================================================================
    
    def update_correlations(self, asset_prices: Dict[str, List[float]]) -> Dict[str, Any]:
        """
        Actualiza análisis de correlaciones entre activos.
        
        Args:
            asset_prices: Dict con precios por activo
            
        Returns:
            Análisis de correlaciones
        """
        # Cargar datos
        for asset, prices in asset_prices.items():
            self.multi_asset_analyzer.add_asset_prices(asset, prices)
        
        # Calcular correlaciones
        self.correlations = self.multi_asset_analyzer.calculate_correlations()
        self.last_analysis = datetime.now()
        
        return {
            'correlations': self.correlations,
            'analysis_time': self.last_analysis.isoformat()
        }
    
    def find_trading_pairs(self, correlation_threshold: float = 0.7) -> Dict[str, List[str]]:
        """
        Identifica pares de activos correlacionados para arbitraje estadístico.
        
        Args:
            correlation_threshold: Umbral mínimo de correlación
            
        Returns:
            Pares de activos correlacionados
        """
        if not self.correlations:
            return {}
        
        pairs = {}
        for asset, corr_dict in self.correlations.items():
            correlated = [
                other for other, corr_value in corr_dict.items()
                if abs(corr_value) >= correlation_threshold and asset < other
            ]
            if correlated:
                pairs[asset] = correlated
        
        return pairs
    
    def detect_diverging_pairs(self) -> List[Dict[str, Any]]:
        """
        Detecta pares correlacionados que están divergiendo.
        
        Ideal para mean reversion strategies.
        
        Returns:
            Lista de divergencias detectadas
        """
        pairs = self.find_trading_pairs(correlation_threshold=0.5)
        divergences = []
        
        for asset1, asset2_list in pairs.items():
            for asset2 in asset2_list:
                div_analysis = self.multi_asset_analyzer.detect_divergence(asset1, asset2)
                if 'error' not in div_analysis:
                    divergences.append({
                        'pair': f"{asset1}/{asset2}",
                        'analysis': div_analysis
                    })
        
        return divergences
    
    def get_portfolio_risk_analysis(self, weights: Dict[str, float]) -> Dict[str, Any]:
        """
        Analiza riesgo del portafolio basado en correlaciones.
        
        Args:
            weights: Pesos de activos en portafolio
            
        Returns:
            Análisis de riesgo
        """
        return self.multi_asset_analyzer.calculate_portfolio_diversification(weights)
    
    # ============================================================================
    # Integrated Intelligence Methods
    # ============================================================================
    
    def generate_phase4_signal(self, asset: str, recent_prices: List[float],
                              correlations: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
        """
        Genera señal de trading integrando todos los componentes de Phase 4.
        
        Args:
            asset: Activo a analizar
            recent_prices: Últimos precios
            correlations: Correlaciones con otros activos
            
        Returns:
            Señal de trading avanzada
        """
        signal = {
            'asset': asset,
            'timestamp': datetime.now().isoformat(),
            'components': {}
        }
        
        # Componente 1: LSTM Predictions
        if self.lstm_trained:
            lstm_pred = self.predict_with_lstm(asset, recent_prices)
            if 'error' not in lstm_pred:
                signal['components']['lstm'] = lstm_pred
        
        # Componente 2: RL Action
        if self.rl_trained:
            rl_action = self.get_rl_action({
                'price': recent_prices[-1],
                'capital': self.config.get('trading_capital', 1000),
                'position': 0
            })
            signal['components']['reinforcement_learning'] = rl_action
        
        # Componente 3: Correlations
        if correlations:
            signal['components']['correlations'] = correlations
            # Buscar divergencias
            div_analysis = self.multi_asset_analyzer.detect_divergence(
                asset, list(correlations.keys())[0]
            ) if correlations else {}
            if 'error' not in div_analysis:
                signal['components']['divergence_analysis'] = div_analysis
        
        # Componente 4: Consenso
        consensus = self._calculate_consensus(signal['components'])
        signal['consensus'] = consensus
        signal['recommended_action'] = consensus['action']
        signal['confidence'] = consensus['confidence']
        
        return signal
    
    def _calculate_consensus(self, components: Dict[str, Any]) -> Dict[str, Any]:
        """Calcula consenso entre componentes."""
        votes = {'UP': 0, 'DOWN': 0, 'HOLD': 0}
        confidences = []
        
        # LSTM vote
        if 'lstm' in components and 'direction' in components['lstm']:
            votes[components['lstm']['direction']] += 1
            confidences.append(components['lstm'].get('confidence', 0))
        
        # RL vote
        if 'reinforcement_learning' in components:
            rl_action = components['reinforcement_learning'].get('action', 'HOLD')
            if rl_action in votes:
                votes[rl_action] += 1
                confidences.append(abs(components['reinforcement_learning'].get('confidence', 0)))
        
        # Determinar acción ganadora
        action = max(votes, key=votes.get)
        confidence = np.mean(confidences) if confidences else 0
        
        return {
            'action': action,
            'confidence': float(confidence),
            'votes': votes
        }
    
    def get_phase4_summary(self) -> Dict[str, Any]:
        """Obtiene resumen del estado de Phase 4."""
        return {
            'lstm_trained': self.lstm_trained,
            'rl_trained': self.rl_trained,
            'assets_analyzed': len(self.asset_predictions),
            'correlations_available': len(self.correlations) > 0,
            'last_analysis': self.last_analysis.isoformat() if self.last_analysis else None,
            'lstm_models': {
                'predictor': 'trained' if self.lstm_trained else 'not_trained',
                'encoder_decoder': 'available'
            },
            'rl_agents': {
                'q_learning': 'trained' if self.q_learning_agent else 'not_trained',
                'policy_gradient': 'available'
            },
            'multi_asset': {
                'active_correlations': len(self.correlations),
                'analysis_window': self.multi_asset_analyzer.window_size
            }
        }
