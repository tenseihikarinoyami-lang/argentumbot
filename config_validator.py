"""
Configuration Validator - Validates configuration files for integrity and security.
"""

import json
import os
from pathlib import Path
from typing import Dict, List, Tuple, Any
from logger_config import setup_logger

logger = setup_logger(__name__)


class ConfigValidator:
    """Validates trading bot configuration files."""
    
    # Required configuration keys
    REQUIRED_KEYS = {
        'broker': str,
        'timeframes': list,
        'assets': list,
        'indicators': dict,
        'ml_settings': dict,
        'web_server': dict,
        'notifications': dict
    }
    
    # Sub-keys for nested dictionaries
    REQUIRED_ML_SETTINGS = {
        'min_confidence': float,
        'min_ml_win_probability': float,
        'learning_rate': float,
        'training_window': int,
        'payout_assumed': float
    }
    
    REQUIRED_WEB_SERVER = {
        'host': str,
        'port': int
    }
    
    REQUIRED_NOTIFICATIONS = {
        'telegram_token': str,
        'telegram_chat_id': str
    }
    
    REQUIRED_INDICATORS = {
        'rsi_period': int,
        'rsi_overbought': int,
        'rsi_oversold': int,
        'macd_fast': int,
        'macd_slow': int,
        'macd_signal': int,
        'bb_period': int,
        'bb_std': int,
        'ema_periods': list,
        'stochastic_k': int,
        'stochastic_d': int
    }
    
    @staticmethod
    def validate_config_file(config_path: str) -> Tuple[bool, List[str], List[str]]:
        """
        Validate configuration file.
        
        Args:
            config_path: Path to configuration JSON file
            
        Returns:
            Tuple of (is_valid, error_messages, warning_messages)
        """
        errors: List[str] = []
        warnings: List[str] = []
        
        # Check if file exists
        if not os.path.exists(config_path):
            return False, [f"Configuration file not found: {config_path}"], []
        
        # Check if file is readable
        if not os.access(config_path, os.R_OK):
            return False, [f"Configuration file is not readable: {config_path}"], []
        
        try:
            with open(config_path, 'r') as f:
                config = json.load(f)
        except json.JSONDecodeError as e:
            return False, [f"Invalid JSON in configuration file: {e}"], []
        except Exception as e:
            return False, [f"Error reading configuration file: {e}"], []
        
        # Validate configuration structure
        errors.extend(ConfigValidator._validate_structure(config))
        
        # Validate specific values
        errors.extend(ConfigValidator._validate_values(config))
        
        # Security checks (separate errors from warnings)
        errors_security, warnings_security = ConfigValidator._validate_security_separated(config)
        errors.extend(errors_security)
        warnings.extend(warnings_security)
        
        return len(errors) == 0, errors, warnings
    
    @staticmethod
    def _validate_structure(config: Dict[str, Any]) -> List[str]:
        """Validate configuration structure."""
        errors: List[str] = []
        
        # Check required top-level keys
        for key, expected_type in ConfigValidator.REQUIRED_KEYS.items():
            if key not in config:
                errors.append(f"Missing required key: '{key}'")
            elif not isinstance(config[key], expected_type):
                errors.append(f"Key '{key}' should be {expected_type.__name__}, got {type(config[key]).__name__}")
        
        # Check ML settings
        if 'ml_settings' in config:
            for key, expected_type in ConfigValidator.REQUIRED_ML_SETTINGS.items():
                if key not in config['ml_settings']:
                    errors.append(f"Missing required ML setting: '{key}'")
                elif not isinstance(config['ml_settings'][key], expected_type):
                    errors.append(f"ML setting '{key}' should be {expected_type.__name__}")
        
        # Check Web Server settings
        if 'web_server' in config:
            for key, expected_type in ConfigValidator.REQUIRED_WEB_SERVER.items():
                if key not in config['web_server']:
                    errors.append(f"Missing required web server setting: '{key}'")
                elif not isinstance(config['web_server'][key], expected_type):
                    errors.append(f"Web server setting '{key}' should be {expected_type.__name__}")
        
        # Check Notifications settings
        if 'notifications' in config:
            for key, expected_type in ConfigValidator.REQUIRED_NOTIFICATIONS.items():
                if key not in config['notifications']:
                    errors.append(f"Missing required notification setting: '{key}'")
                elif not isinstance(config['notifications'][key], expected_type):
                    errors.append(f"Notification setting '{key}' should be {expected_type.__name__}")
        
        # Check Indicators settings
        if 'indicators' in config:
            for key, expected_type in ConfigValidator.REQUIRED_INDICATORS.items():
                if key not in config['indicators']:
                    errors.append(f"Missing required indicator setting: '{key}'")
                elif not isinstance(config['indicators'][key], expected_type):
                    errors.append(f"Indicator setting '{key}' should be {expected_type.__name__}")
        
        return errors
    
    @staticmethod
    def _validate_values(config: Dict[str, Any]) -> List[str]:
        """Validate configuration values."""
        errors: List[str] = []
        
        # Validate timeframes
        if 'timeframes' in config:
            if not config['timeframes']:
                errors.append("Timeframes list cannot be empty")
            else:
                for tf in config['timeframes']:
                    if not isinstance(tf, int) or tf <= 0:
                        errors.append(f"Invalid timeframe: {tf}. Must be positive integer.")
        
        # Validate assets
        if 'assets' in config:
            if not config['assets']:
                errors.append("Assets list cannot be empty")
        
        # Validate indicator periods
        if 'indicators' in config:
            ind = config['indicators']
            
            if 'rsi_period' in ind and ind['rsi_period'] <= 0:
                errors.append("RSI period must be positive")
            
            if 'bb_period' in ind and ind['bb_period'] <= 0:
                errors.append("Bollinger Band period must be positive")
            
            if 'stochastic_k' in ind and ind['stochastic_k'] <= 0:
                errors.append("Stochastic K period must be positive")
        
        # Validate ML settings
        if 'ml_settings' in config:
            ml = config['ml_settings']
            
            if 'min_confidence' in ml:
                if not (0 <= ml['min_confidence'] <= 1):
                    errors.append("min_confidence must be between 0 and 1")
            
            if 'min_ml_win_probability' in ml:
                if not (0 <= ml['min_ml_win_probability'] <= 1):
                    errors.append("min_ml_win_probability must be between 0 and 1")
            
            if 'learning_rate' in ml:
                if not (0 < ml['learning_rate'] <= 1):
                    errors.append("learning_rate must be between 0 and 1")
        
        # Validate web server port
        if 'web_server' in config:
            ws = config['web_server']
            if 'port' in ws:
                if not (1 <= ws['port'] <= 65535):
                    errors.append(f"Web server port must be between 1 and 65535, got {ws['port']}")
        
        return errors
    
    @staticmethod
    def _validate_security(config: Dict[str, Any]) -> List[str]:
        """Validate security-related configuration (deprecated - use _validate_security_separated)."""
        errors, _ = ConfigValidator._validate_security_separated(config)
        return errors
    
    @staticmethod
    def _validate_security_separated(config: Dict[str, Any]) -> Tuple[List[str], List[str]]:
        """
        Validate security-related configuration.
        
        Returns:
            Tuple of (critical_errors, warnings)
            Placeholders are warnings, not critical errors - allows initial setup.
        """
        errors: List[str] = []
        warnings: List[str] = []
        
        # Check for placeholder values in sensitive fields
        if 'notifications' in config:
            notif = config['notifications']
            
            if 'telegram_token' in notif:
                token = notif['telegram_token']
                if token == "YOUR_TOKEN_HERE" or "INSERT_YOUR_TOKEN_HERE" in token:
                    warnings.append(
                        "SECURITY WARNING: Telegram token is still a placeholder. "
                        "Update .env file with actual token before running in production."
                    )
                elif not token or len(token) < 10:
                    errors.append("Telegram token appears invalid (too short)")
            
            if 'telegram_chat_id' in notif:
                chat_id = notif['telegram_chat_id']
                if chat_id == "YOUR_CHAT_ID_HERE" or "INSERT_YOUR_CHAT_ID_HERE" in str(chat_id):
                    warnings.append(
                        "SECURITY WARNING: Telegram chat ID is still a placeholder. "
                        "Update .env file with actual chat ID before running in production."
                    )
        
        return errors, warnings
    
    @staticmethod
    def print_validation_report(config_path: str) -> bool:
        """
        Print validation report and return validation status.
        
        Args:
            config_path: Path to configuration file
            
        Returns:
            True if valid (no critical errors), False otherwise
        """
        is_valid, errors, warnings = ConfigValidator.validate_config_file(config_path)
        
        if is_valid:
            logger.info(f"Configuration file '{config_path}' is VALID")
            
            # Show warnings if any
            if warnings:
                logger.warning(f"Found {len(warnings)} warning(s):")
                for i, warning in enumerate(warnings, 1):
                    logger.warning(f"   {i}. {warning}")
            
            return True
        else:
            logger.error(f"Configuration file '{config_path}' has {len(errors)} error(s):")
            for i, error in enumerate(errors, 1):
                logger.error(f"   {i}. {error}")
            
            # Also show warnings if any
            if warnings:
                logger.warning(f"Also found {len(warnings)} warning(s):")
                for i, warning in enumerate(warnings, 1):
                    logger.warning(f"   {i}. {warning}")
            
            return False


def validate_and_load_config(config_path: str = 'config.json') -> Dict[str, Any]:
    """
    Validate and load configuration file.
    
    Args:
        config_path: Path to configuration file
        
    Returns:
        Configuration dictionary if valid, raises exception otherwise
    """
    if not ConfigValidator.print_validation_report(config_path):
        raise ValueError(f"Configuration validation failed for {config_path}")
    
    with open(config_path, 'r') as f:
        return json.load(f)


if __name__ == "__main__":
    # Test configuration validation
    ConfigValidator.print_validation_report('config.json')