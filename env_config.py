"""
Environment Configuration Manager
Carga variables desde .env de forma segura
"""

import os
from typing import Optional, Dict, Any
import json

class EnvConfig:
    """Gestor de configuración desde variables de entorno (.env)"""
    
    _instance = None
    _env_loaded = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not EnvConfig._env_loaded:
            self._load_env_file()
            EnvConfig._env_loaded = True
    
    @staticmethod
    def _load_env_file(env_path: str = '.env'):
        """Cargar variables desde archivo .env"""
        if os.path.exists(env_path):
            with open(env_path, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        key = key.strip()
                        value = value.strip()
                        # No sobrescribir si ya existe en os.environ
                        if key not in os.environ:
                            os.environ[key] = value
    
    @staticmethod
    def get(key: str, default: Any = None) -> Any:
        """
        Obtener valor de variable de entorno
        
        Args:
            key: Nombre de la variable
            default: Valor por defecto si no existe
        
        Returns:
            Valor de la variable o default
        """
        value = os.getenv(key, default)
        
        if value is None:
            return default
        
        # Convertir strings a tipos nativos
        if isinstance(value, str):
            if value.lower() in ('true', 'yes', '1'):
                return True
            elif value.lower() in ('false', 'no', '0'):
                return False
            elif value.isdigit():
                return int(value)
            elif value.replace('.', '', 1).isdigit():
                return float(value)
        
        return value
    
    @staticmethod
    def get_int(key: str, default: int = 0) -> int:
        value = EnvConfig.get(key, default)
        return int(value) if value is not None else default
    
    @staticmethod
    def get_float(key: str, default: float = 0.0) -> float:
        value = EnvConfig.get(key, default)
        return float(value) if value is not None else default
    
    @staticmethod
    def get_bool(key: str, default: bool = False) -> bool:
        value = EnvConfig.get(key, default)
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.lower() in ('true', 'yes', '1')
        return bool(value)
    
    @staticmethod
    def merge_with_config(config_path: str = 'config.json') -> Dict[str, Any]:
        """
        Fusionar configuración de .env con config.json
        Las variables de .env tienen prioridad
        
        Args:
            config_path: Ruta del archivo config.json
        
        Returns:
            Configuración fusionada
        """
        with open(config_path, 'r') as f:
            config = json.load(f)
        
        env_config = EnvConfig()
        
        # Reemplazar valores sensibles desde .env
        if 'notifications' in config:
            token = env_config.get('TELEGRAM_TOKEN')
            chat_id = env_config.get('TELEGRAM_CHAT_ID')
            
            if token:
                config['notifications']['telegram_token'] = token
            if chat_id:
                config['notifications']['telegram_chat_id'] = chat_id
        
        if 'web_server' in config:
            host = env_config.get('WEB_HOST')
            port = env_config.get_int('WEB_PORT')
            
            if host:
                config['web_server']['host'] = host
            if port:
                config['web_server']['port'] = port
        
        # Agregar modo de bot
        config['bot_mode'] = env_config.get('BOT_MODE', 'free')
        
        return config


# Singleton instance
env = EnvConfig()

if __name__ == '__main__':
    env = EnvConfig()
    print("Testing EnvConfig:")
    print(f"TELEGRAM_TOKEN: {env.get('TELEGRAM_TOKEN')[:10]}...")
    print(f"BOT_MODE: {env.get('BOT_MODE')}")
    print(f"WEB_PORT: {env.get_int('WEB_PORT')}")
