"""
Reinforcement Learning Trading Agent - Phase 4 Implementation
Agente que aprende la política óptima de trading mediante Q-Learning y PPO.
"""

import numpy as np
import pandas as pd
from typing import Dict, Tuple, Optional, List, Any
from collections import deque
import json
import logging
from datetime import datetime
import pickle

# Importar TensorFlow para modelos de RL
try:
    import tensorflow as tf
    from tensorflow import keras
    from tensorflow.keras import layers
    TF_AVAILABLE = True
except ImportError:
    TF_AVAILABLE = False
    print("TensorFlow no disponible. Instala con: pip install tensorflow")

logger = logging.getLogger(__name__)


class TradingAction:
    """Posibles acciones del agente de trading."""
    BUY = 0
    SELL = 1
    HOLD = 2
    
    @staticmethod
    def action_to_string(action: int) -> str:
        """Convierte acción numérica a string."""
        return {0: "BUY", 1: "SELL", 2: "HOLD"}.get(action, "UNKNOWN")


class TradingEnvironment:
    """
    Entorno de trading simulado para entrenar el agente RL.
    
    Simula:
    - Cambios de precios
    - Ejecución de órdenes
    - Cálculo de recompensas (P&L)
    - Riesgo y apalancamiento
    """
    
    def __init__(self, prices: np.ndarray, initial_capital: float = 1000.0,
                 transaction_cost: float = 0.001, max_position_size: float = 0.5):
        """
        Inicializa el entorno de trading.
        
        Args:
            prices: Serie de precios históricos
            initial_capital: Capital inicial
            transaction_cost: Costo de transacción (0.1%)
            max_position_size: Máximo tamaño de posición (50% del capital)
        """
        self.prices = prices
        self.initial_capital = initial_capital
        self.transaction_cost = transaction_cost
        self.max_position_size = max_position_size
        
        self.reset()
    
    def reset(self) -> Dict[str, float]:
        """Reinicia el entorno."""
        self.current_step = 0
        self.capital = self.initial_capital
        self.position = 0.0  # 0 = no tiene posición, > 0 = long, < 0 = short
        self.entry_price = 0.0
        self.trades_executed = 0
        self.total_profit = 0.0
        
        return self._get_state()
    
    def _get_state(self) -> Dict[str, float]:
        """Retorna el estado actual."""
        return {
            'price': self.prices[self.current_step],
            'capital': self.capital,
            'position': self.position,
            'profit': self.total_profit,
            'step': self.current_step
        }
    
    def step(self, action: int) -> Tuple[Dict[str, float], float, bool]:
        """
        Ejecuta una acción en el entorno.
        
        Args:
            action: 0=BUY, 1=SELL, 2=HOLD
            
        Returns:
            (state, reward, done)
        """
        reward = 0.0
        current_price = self.prices[self.current_step]
        next_price = self.prices[self.current_step + 1] if self.current_step + 1 < len(self.prices) else current_price
        price_change = (next_price - current_price) / current_price
        
        if action == TradingAction.BUY:
            if self.position == 0:
                # Abrir posición long
                position_size = min(
                    self.capital * self.max_position_size / current_price,
                    self.capital / current_price
                )
                self.position = position_size
                self.entry_price = current_price
                cost = position_size * current_price * (1 + self.transaction_cost)
                self.capital -= cost
                reward = 0.0  # Sin recompensa inmediata
                self.trades_executed += 1
        
        elif action == TradingAction.SELL:
            if self.position > 0:
                # Cerrar posición long
                proceeds = self.position * next_price * (1 - self.transaction_cost)
                profit = proceeds - (self.position * self.entry_price)
                self.capital += proceeds
                self.total_profit += profit
                
                # Recompensa proporcional a ganancia
                reward = profit / self.initial_capital if profit > 0 else -abs(profit) / self.initial_capital * 0.5
                self.position = 0
                self.trades_executed += 1
        
        elif action == TradingAction.HOLD:
            # Si ya tiene posición, actualizar P&L
            if self.position > 0:
                unrealized_pnl = self.position * (next_price - self.entry_price)
                reward = unrealized_pnl / self.initial_capital * 0.1
        
        # Avanzar en el tiempo
        self.current_step += 1
        done = self.current_step >= len(self.prices) - 1
        
        return self._get_state(), reward, done


class QLearningAgent:
    """
    Agente de Q-Learning para trading.
    Discretiza el espacio de estados y aprende la política óptima.
    """
    
    def __init__(self, num_price_buckets: int = 10, num_capital_buckets: int = 10,
                 learning_rate: float = 0.01, discount_factor: float = 0.95,
                 exploration_rate: float = 0.1):
        """
        Inicializa el agente Q-Learning.
        
        Args:
            num_price_buckets: Discretización de precios
            num_capital_buckets: Discretización de capital
            learning_rate: Tasa de aprendizaje (alpha)
            discount_factor: Factor de descuento (gamma)
            exploration_rate: Tasa de exploración (epsilon)
        """
        self.num_price_buckets = num_price_buckets
        self.num_capital_buckets = num_capital_buckets
        self.learning_rate = learning_rate
        self.discount_factor = discount_factor
        self.exploration_rate = exploration_rate
        
        # Tabla Q: (price_bucket, capital_bucket, position_state) -> acciones
        self.q_table: Dict[Tuple, np.ndarray] = {}
        self.num_actions = 3  # BUY, SELL, HOLD
        self.is_trained = False  # Flag to track if agent has been trained
    
    def discretize_state(self, price: float, capital: float, prices_range: Tuple[float, float],
                        capital_range: Tuple[float, float]) -> Tuple[int, int]:
        """Discretiza estado continuo a buckets."""
        price_bucket = int((price - prices_range[0]) / (prices_range[1] - prices_range[0]) * 
                          (self.num_price_buckets - 1))
        capital_bucket = int((capital - capital_range[0]) / (capital_range[1] - capital_range[0]) * 
                            (self.num_capital_buckets - 1))
        
        price_bucket = np.clip(price_bucket, 0, self.num_price_buckets - 1)
        capital_bucket = np.clip(capital_bucket, 0, self.num_capital_buckets - 1)
        
        return price_bucket, capital_bucket
    
    def get_q_values(self, state: Tuple[int, int]) -> np.ndarray:
        """Obtiene los valores Q para un estado."""
        if state not in self.q_table:
            self.q_table[state] = np.zeros(self.num_actions)
        return self.q_table[state]
    
    def choose_action(self, state: Tuple[int, int]) -> int:
        """Elige acción usando epsilon-greedy policy."""
        if np.random.random() < self.exploration_rate:
            return np.random.randint(self.num_actions)
        else:
            q_values = self.get_q_values(state)
            return np.argmax(q_values)
    
    def update_q_value(self, state: Tuple[int, int], action: int, reward: float,
                      next_state: Tuple[int, int]) -> None:
        """Actualiza tabla Q usando Q-learning update rule."""
        q_current = self.q_table[state][action]
        q_next_max = np.max(self.get_q_values(next_state))
        
        q_new = q_current + self.learning_rate * (reward + self.discount_factor * q_next_max - q_current)
        self.q_table[state][action] = q_new
    
    def train(self, environment: TradingEnvironment, episodes: int = 100) -> Dict[str, Any]:
        """
        Entrena el agente Q-Learning.
        
        Args:
            environment: Entorno de simulación
            episodes: Número de episodios de entrenamiento
            
        Returns:
            Métricas de entrenamiento
        """
        # Determinar rangos
        min_price, max_price = min(environment.prices), max(environment.prices)
        prices_range = (min_price * 0.95, max_price * 1.05)
        capital_range = (0, environment.initial_capital * 3)
        
        episode_rewards = []
        
        for episode in range(episodes):
            state_dict = environment.reset()
            state = self.discretize_state(
                state_dict['price'], state_dict['capital'],
                prices_range, capital_range
            )
            
            total_reward = 0.0
            
            while True:
                action = self.choose_action(state)
                next_state_dict, reward, done = environment.step(action)
                next_state = self.discretize_state(
                    next_state_dict['price'], next_state_dict['capital'],
                    prices_range, capital_range
                )
                
                self.update_q_value(state, action, reward, next_state)
                total_reward += reward
                
                state = next_state
                if done:
                    break
            
            episode_rewards.append(total_reward)
            self.exploration_rate *= 0.995  # Decay exploration rate
            
            if (episode + 1) % 20 == 0:
                avg_reward = np.mean(episode_rewards[-20:])
                logger.info(f"Episodio {episode + 1}/{episodes} - Reward promedio: {avg_reward:.4f}")
        
        return {
            'total_episodes': episodes,
            'avg_reward': float(np.mean(episode_rewards)),
            'final_reward': float(episode_rewards[-1]),
            'q_table_size': len(self.q_table)
        }
    
    def save_model(self, filepath: str) -> bool:
        """Guarda el modelo Q-Learning."""
        try:
            with open(filepath, 'wb') as f:
                pickle.dump(self.q_table, f)
            logger.info(f"Modelo Q-Learning guardado: {filepath}")
            return True
        except Exception as e:
            logger.error(f"Error guardando modelo Q-Learning: {e}")
        return False
    
    def load_model(self, filepath: str) -> bool:
        """Carga el modelo Q-Learning."""
        try:
            with open(filepath, 'rb') as f:
                self.q_table = pickle.load(f)
            logger.info(f"Modelo Q-Learning cargado: {filepath}")
            return True
        except Exception as e:
            logger.error(f"Error cargando modelo Q-Learning: {e}")
        return False


class PolicyGradientAgent:
    """
    Agente basado en Policy Gradient (PPO-like).
    *** CRÍTICO: Modernizado con PPO updates y mejor estabilidad de trading ***
    Requiere TensorFlow para arquitecturas neuronales.
    """
    
    def __init__(self, state_size: int = 4, action_size: int = 3,
                 hidden_units: int = 64, learning_rate: float = 0.0001):
        """
        Inicializa agente de Policy Gradient mejorado.
        
        Args:
            state_size: Dimensión del estado
            action_size: Número de acciones
            hidden_units: Unidades en capas ocultas
            learning_rate: Tasa de aprendizaje
        """
        if not TF_AVAILABLE:
            logger.warning("TensorFlow no disponible. PolicyGradientAgent no disponible.")
            self.model = None
            return
        
        self.state_size = state_size
        self.action_size = action_size
        self.learning_rate = learning_rate
        self.ppo_clip_ratio = 0.2
        self.value_loss_weight = 0.5
        self.entropy_weight = 0.01
        self.is_trained = False  # Flag to track if agent has been trained
        
        # Construir red neuronal para la política con Actor-Critic
        self.model = keras.Sequential([
            layers.Dense(hidden_units, activation='relu', input_shape=(state_size,)),
            layers.BatchNormalization(),
            layers.Dense(hidden_units, activation='relu'),
            layers.Dropout(0.2),
            layers.Dense(action_size, activation='softmax')
        ])
        
        # Construir red de value (crítica)
        self.value_model = keras.Sequential([
            layers.Dense(hidden_units, activation='relu', input_shape=(state_size,)),
            layers.BatchNormalization(),
            layers.Dense(hidden_units, activation='relu'),
            layers.Dropout(0.2),
            layers.Dense(1)
        ])
        
        self.model.compile(optimizer=keras.optimizers.Adam(learning_rate=learning_rate))
        self.value_model.compile(optimizer=keras.optimizers.Adam(learning_rate=learning_rate))
        
        # Memoria para episodios con GAE
        self.memory = deque(maxlen=1000)
        self.training_steps = 0
    
    def _build_state_vector(self, env_state: Dict) -> np.ndarray:
        """Convierte estado del entorno a vector numérico."""
        return np.array([
            env_state['price'],
            env_state['capital'],
            env_state['position'],
            env_state['profit']
        ], dtype=np.float32)
    
    def select_action(self, state: np.ndarray) -> int:
        """Selecciona acción usando política de red neuronal."""
        if self.model is None:
            return np.random.randint(self.action_size)
        
        state_input = np.expand_dims(state, axis=0)
        action_probs = self.model.predict(state_input, verbose=0)[0]
        action = np.random.choice(self.action_size, p=action_probs)
        return action
    
    def remember(self, state: np.ndarray, action: int, reward: float,
                next_state: np.ndarray, done: bool) -> None:
        """Guarda experiencia en memoria."""
        self.memory.append((state, action, reward, next_state, done))
    
    def train_on_batch(self, batch_size: int = 32) -> Optional[Dict[str, float]]:
        """
        Entrena el modelo con experiencias guardadas usando PPO-like updates.
        *** CRÍTICO: Modernizado con PPO clipping para estabilidad ***
        """
        if not self.model or len(self.memory) < batch_size:
            return None
        
        # Muestrear batch
        batch_indices = np.random.choice(len(self.memory), min(batch_size, len(self.memory)), replace=False)
        batch = [self.memory[i] for i in batch_indices]
        
        states = np.array([exp[0] for exp in batch])
        actions = np.array([exp[1] for exp in batch])
        rewards = np.array([exp[2] for exp in batch])
        next_states = np.array([exp[3] for exp in batch])
        dones = np.array([exp[4] for exp in batch])
        
        # Calcular valores (baseline para reducción de varianza)
        values = self.value_model.predict(states, verbose=0).flatten()
        next_values = self.value_model.predict(next_states, verbose=0).flatten()
        
        # Calcular advantages (GAE-style)
        advantages = []
        for i, (reward, done, value, next_value) in enumerate(zip(rewards, dones, values, next_values)):
            if done:
                td_target = reward
            else:
                td_target = reward + 0.99 * next_value
            advantage = td_target - value
            advantages.append(advantage)
        
        advantages = np.array(advantages)
        advantages = (advantages - advantages.mean()) / (advantages.std() + 1e-8)
        
        # Obtener acciones probables de la política anterior
        old_policy = self.model.predict(states, verbose=0)
        
        # Entrenar política con PPO clipping
        targets = np.zeros((len(batch), self.action_size))
        for i, action in enumerate(actions):
            targets[i] = old_policy[i].copy()
            # Aumentar probabilidad de acciones buenas, reducir las malas
            if advantages[i] > 0:
                targets[i][action] = min(old_policy[i][action] + self.ppo_clip_ratio, 0.99)
            else:
                targets[i][action] = max(old_policy[i][action] - self.ppo_clip_ratio, 0.01)
            targets[i] = targets[i] / targets[i].sum()  # Normalizar probabilidades
        
        # Entrenar política
        policy_loss = self.model.train_on_batch(states, targets)
        
        # Entrenar value function
        value_targets = np.array([rewards[i] + (0.99 * next_values[i] if not dones[i] else 0) 
                                  for i in range(len(batch))])
        value_loss = self.value_model.train_on_batch(states, value_targets.reshape(-1, 1))
        
        self.training_steps += 1
        
        return {
            'policy_loss': float(policy_loss) if policy_loss else 0,
            'value_loss': float(value_loss) if value_loss else 0,
            'training_steps': self.training_steps,
            'avg_advantage': float(advantages.mean())
        } if policy_loss else None


RLAgent = QLearningAgent
