"""
State Persistence Module - Bot State Management and Recovery
Manages saving and loading bot state to recover from crashes.
*** CRÍTICO: Permite que el bot continúe desde donde se interrumpió ***
"""

import json
import pickle
import os
from datetime import datetime
from typing import Dict, Any, Optional
from logger_config import setup_logger

logger = setup_logger(__name__)


class BotStatePersistence:
    """
    Gestiona persistencia del estado del bot para recuperación ante crashes.
    """
    
    def __init__(self, state_file: str = 'bot_state.json', 
                 models_dir: str = 'bot_models'):
        """
        Inicializa el sistema de persistencia.
        
        Args:
            state_file: Ruta del archivo JSON de estado
            models_dir: Directorio para guardar modelos
        """
        self.state_file = state_file
        self.models_dir = models_dir
        self.last_save_time = None
        
        if not os.path.exists(models_dir):
            os.makedirs(models_dir, exist_ok=True)
        
        logger.info(f"[PERSISTENCE] Sistema de persistencia inicializado")
    
    def save_bot_state(self, bot_instance: Any) -> bool:
        """
        Guarda el estado completo del bot.
        *** CRÍTICO: Se llama periódicamente para snapshot del estado ***
        
        Args:
            bot_instance: Instancia del TradingBot
            
        Returns:
            True si se guardó exitosamente
        """
        try:
            state = {
                'timestamp': datetime.now().isoformat(),
                'version': '1.0',
                'bot_state': {
                    'running': bot_instance.running,
                    'current_mode': bot_instance.mode_manager.get_current_mode().value if bot_instance.mode_manager else None,
                    'mode_info': bot_instance.mode_manager.get_mode_info() if bot_instance.mode_manager else {},
                },
                'risk_manager': {
                    'current_balance': bot_instance.risk_manager.current_balance if hasattr(bot_instance.risk_manager, 'current_balance') else 0,
                    'daily_loss': bot_instance.risk_manager.daily_loss if hasattr(bot_instance.risk_manager, 'daily_loss') else 0,
                    'consecutive_losses': bot_instance.risk_manager.consecutive_losses if hasattr(bot_instance.risk_manager, 'consecutive_losses') else 0,
                    'can_trade': bot_instance.risk_manager.can_trade() if hasattr(bot_instance.risk_manager, 'can_trade') else True,
                },
                'lstm_state': {
                    'is_trained': bot_instance.lstm_predictor.is_trained,
                    'trade_history_count': len(bot_instance.lstm_predictor.trade_history),
                    'retraining_count': bot_instance.lstm_predictor.retraining_count,
                },
                'statistics': {
                    'total_signals': len(bot_instance.last_signals),
                    'last_signals_count': len(bot_instance.last_signals),
                }
            }
            
            with open(self.state_file, 'w') as f:
                json.dump(state, f, indent=2)
            
            self.last_save_time = datetime.now()
            logger.debug(f"[PERSISTENCE] ✓ Estado guardado: {self.state_file}")
            return True
            
        except Exception as e:
            logger.error(f"[PERSISTENCE] Error guardando estado: {e}")
            return False
    
    def load_bot_state(self) -> Optional[Dict[str, Any]]:
        """
        Carga el estado guardado del bot.
        *** CRÍTICO: Se llama al iniciar para recuperar estado anterior ***
        
        Returns:
            Dict con el estado o None si no existe
        """
        try:
            if not os.path.exists(self.state_file):
                logger.info(f"[PERSISTENCE] No hay estado guardado previo")
                return None
            
            with open(self.state_file, 'r') as f:
                state = json.load(f)
            
            logger.info(f"[PERSISTENCE] ✓ Estado cargado desde: {self.state_file}")
            logger.info(f"[PERSISTENCE]   Timestamp: {state.get('timestamp')}")
            logger.info(f"[PERSISTENCE]   Modo: {state.get('bot_state', {}).get('current_mode')}")
            
            return state
            
        except Exception as e:
            logger.error(f"[PERSISTENCE] Error cargando estado: {e}")
            return None
    
    def save_lstm_state(self, lstm_predictor: Any) -> bool:
        """Guarda el estado del modelo LSTM."""
        try:
            state = {
                'timestamp': datetime.now().isoformat(),
                'is_trained': lstm_predictor.is_trained,
                'retraining_count': lstm_predictor.retraining_count,
                'trade_history_count': len(lstm_predictor.trade_history),
                'last_retrain_datetime': lstm_predictor.last_retrain_datetime,
            }
            
            filepath = os.path.join(self.models_dir, 'lstm_state.json')
            with open(filepath, 'w') as f:
                json.dump(state, f, indent=2)
            
            logger.debug(f"[PERSISTENCE] ✓ LSTM state guardado")
            return True
            
        except Exception as e:
            logger.error(f"[PERSISTENCE] Error guardando LSTM state: {e}")
            return False
    
    def save_policy_agent_state(self, policy_agent: Any) -> bool:
        """Guarda el estado del agente de policy gradient."""
        try:
            state = {
                'timestamp': datetime.now().isoformat(),
                'training_steps': policy_agent.training_steps,
                'memory_size': len(policy_agent.memory),
                'learning_rate': policy_agent.learning_rate,
            }
            
            filepath = os.path.join(self.models_dir, 'policy_agent_state.json')
            with open(filepath, 'w') as f:
                json.dump(state, f, indent=2)
            
            logger.debug(f"[PERSISTENCE] ✓ Policy Agent state guardado")
            return True
            
        except Exception as e:
            logger.error(f"[PERSISTENCE] Error guardando Policy Agent state: {e}")
            return False
    
    def apply_saved_state(self, bot_instance: Any, saved_state: Dict[str, Any]) -> bool:
        """
        Aplica el estado guardado a la instancia del bot.
        
        Args:
            bot_instance: Instancia del TradingBot
            saved_state: Estado guardado
            
        Returns:
            True si se aplicó exitosamente
        """
        try:
            bot_state = saved_state.get('bot_state', {})
            mode_info = bot_state.get('mode_info', {})
            
            # Restaurar modo operativo
            current_mode_str = bot_state.get('current_mode', 'MONITOR')
            if current_mode_str and hasattr(bot_instance, 'phase1_system'):
                try:
                    kwargs = {}
                    if current_mode_str == 'AUTO':
                        kwargs['capital'] = mode_info.get('auto_mode_config', {}).get('capital', 1000)
                        kwargs['risk_per_trade'] = mode_info.get('auto_mode_config', {}).get('risk_per_trade', 0.01)
                    elif current_mode_str == 'SEMI_AUTO':
                        kwargs['asset'] = mode_info.get('semi_auto_asset')
                    
                    bot_instance.phase1_system.set_operation_mode(current_mode_str, **kwargs)
                    logger.info(f"[PERSISTENCE] ✓ Modo restaurado: {current_mode_str}")
                except Exception as e:
                    logger.warning(f"[PERSISTENCE] No se pudo restaurar modo: {e}")
            
            # Restaurar running state
            bot_instance.running = bot_state.get('running', False)
            
            logger.info(f"[PERSISTENCE] ✓ Estado del bot aplicado exitosamente")
            return True
            
        except Exception as e:
            logger.error(f"[PERSISTENCE] Error aplicando estado guardado: {e}")
            return False
    
    def create_recovery_checkpoint(self, bot_instance: Any, 
                                  checkpoint_name: str = None) -> str:
        """
        Crea un checkpoint de recuperación nombrado.
        
        Args:
            bot_instance: Instancia del TradingBot
            checkpoint_name: Nombre del checkpoint (timestamp si no se proporciona)
            
        Returns:
            Nombre del checkpoint creado
        """
        try:
            checkpoint_name = checkpoint_name or datetime.now().strftime('%Y%m%d_%H%M%S')
            checkpoint_dir = os.path.join(self.models_dir, f'checkpoint_{checkpoint_name}')
            os.makedirs(checkpoint_dir, exist_ok=True)
            
            # Guardar estado del bot
            state_filepath = os.path.join(checkpoint_dir, 'bot_state.json')
            state = {
                'timestamp': datetime.now().isoformat(),
                'checkpoint_name': checkpoint_name,
                'bot_state': {
                    'running': bot_instance.running,
                    'current_mode': bot_instance.mode_manager.get_current_mode().value if bot_instance.mode_manager else None,
                },
                'risk_manager': {
                    'current_balance': bot_instance.risk_manager.current_balance if hasattr(bot_instance.risk_manager, 'current_balance') else 0,
                }
            }
            
            with open(state_filepath, 'w') as f:
                json.dump(state, f, indent=2)
            
            logger.info(f"[PERSISTENCE] ✓ Checkpoint creado: {checkpoint_name}")
            return checkpoint_name
            
        except Exception as e:
            logger.error(f"[PERSISTENCE] Error creando checkpoint: {e}")
            return None
    
    def cleanup_old_states(self, keep_count: int = 5) -> bool:
        """
        Limpia checkpoints antiguos, manteniendo solo los más recientes.
        
        Args:
            keep_count: Número de checkpoints a mantener
            
        Returns:
            True si se limpió exitosamente
        """
        try:
            checkpoint_dirs = []
            for item in os.listdir(self.models_dir):
                if item.startswith('checkpoint_'):
                    full_path = os.path.join(self.models_dir, item)
                    if os.path.isdir(full_path):
                        checkpoint_dirs.append((full_path, os.path.getmtime(full_path)))
            
            # Ordenar por fecha (más recientes primero)
            checkpoint_dirs.sort(key=lambda x: x[1], reverse=True)
            
            # Eliminar los antiguos
            for checkpoint_path, _ in checkpoint_dirs[keep_count:]:
                try:
                    import shutil
                    shutil.rmtree(checkpoint_path)
                    logger.debug(f"[PERSISTENCE] Checkpoint antiguo eliminado: {checkpoint_path}")
                except Exception as e:
                    logger.warning(f"[PERSISTENCE] No se pudo eliminar checkpoint: {e}")
            
            return True
            
        except Exception as e:
            logger.error(f"[PERSISTENCE] Error limpiando states: {e}")
            return False


_default_persistence = None

def get_persistence():
    global _default_persistence
    if _default_persistence is None:
        _default_persistence = BotStatePersistence()
    return _default_persistence

def save_bot_state(bot_instance: Any) -> bool:
    return get_persistence().save_bot_state(bot_instance)

def load_bot_state() -> Optional[Dict[str, Any]]:
    return get_persistence().load_bot_state()
