"""
Notifications Module - Phase 3 Type Hints Implementation

Sends trading signals and summary notifications via Telegram API.
"""

import requests
from typing import Dict, Any, Optional
from logger_config import setup_logger

logger = setup_logger(__name__)

class Notifier:
    """
    Handles notifications via Telegram API.
    
    Attributes:
        config: Notification configuration dictionary
        telegram_token: Telegram bot token
        telegram_chat_id: Telegram chat ID for notifications
    """
    
    def __init__(self, config: Dict[str, Any]) -> None:
        """
        Initialize notifier with configuration.
        
        Args:
            config: Configuration dictionary with 'notifications' key
        """
        self.config = config.get('notifications', {})
        self.telegram_token = self.config.get('telegram_token')
        self.telegram_chat_id = self.config.get('telegram_chat_id')

    def send_telegram_message(self, message: str, photo_bytes: Optional[bytes] = None) -> None:
        """
        Send message to Telegram with optional photo.
        
        Args:
            message: Message text to send
            photo_bytes: Optional photo bytes to attach
        """
        if not self.telegram_token or not self.telegram_chat_id:
            logger.warning("     ⚠️ Notificador de Telegram desactivado: credenciales faltantes en config.json o .env")
            return

        try:
            if photo_bytes:
                url = f"https://api.telegram.org/bot{self.telegram_token}/sendPhoto"
                files = {'photo': ('chart.png', photo_bytes, 'image/png')}
                data = {
                    'chat_id': self.telegram_chat_id,
                    'caption': message,
                    'parse_mode': 'Markdown'
                }
                response = requests.post(url, data=data, files=files, timeout=10)
            else:
                url = f"https://api.telegram.org/bot{self.telegram_token}/sendMessage"
                data = {
                    'chat_id': self.telegram_chat_id,
                    'text': message,
                    'parse_mode': 'Markdown'
                }
                response = requests.post(url, data=data, timeout=5)
            if response.status_code != 200:
                logger.error(f"     ⚠️ Telegram respondió {response.status_code}: {response.text}")
        except requests.exceptions.RequestException as e:
            logger.error(f"     ⚠️ Error enviando notificación a Telegram: {e}")
    
    def send_telegram_photo(self, photo_bytes: Optional[bytes], caption: str = "") -> None:
        """
        Send a photo to Telegram with optional caption.
        
        Args:
            photo_bytes: Photo bytes to send
            caption: Optional caption for the photo
        """
        if photo_bytes:
            self.send_telegram_message(message=caption, photo_bytes=photo_bytes)
    
    def send_signal_notification(self, signal_data: Dict[str, Any], 
                                screenshot_bytes: Optional[bytes] = None) -> None:
        """
        Send trading signal notification to Telegram.
        
        Args:
            signal_data: Signal data dictionary with asset, direction, confidence, etc.
            screenshot_bytes: Optional screenshot to attach
        """
        from datetime import datetime
        
        # 🎯 Agregar timestamp
        timestamp = datetime.now().strftime('%H:%M:%S')
        
        # 🎯 IMPROVED: Mensaje detallado para bot SIN FILTROS
        asset = signal_data.get('asset', 'UNKNOWN')
        direction = signal_data.get('direction', '?').upper()
        confidence = signal_data.get('confidence', 0)
        
        # Header simplificado (sin filtros = todas se ejecutan)
        header = "✅ *OPERACIÓN INICIADA* ✅"
        
        message = (
            f"{header}\n\n"
            f"Activo: *{asset}*\n"
            f"Dirección: *{direction}*\n"
            f"Confianza: *{confidence*100:.0f}%*\n"
            f"Hora: *{timestamp}*\n"
        )
        
        # Info adicional si está disponible
        if signal_data.get('timeframe'):
            message += f"Timeframe: *{signal_data['timeframe']} min*\n"
        
        if signal_data.get('ml_probability') is not None:
            message += f"Prob. ML: *{signal_data['ml_probability']*100:.0f}%*\n"
        
        # Log de la notificación
        logger.info(f"[TELEGRAM] ✅ Enviando operación {asset} {direction} ({confidence*100:.0f}%)")
        
        self.send_telegram_message(message, photo_bytes=screenshot_bytes)

    def send_trade_result(self, trade_data: Dict[str, Any]) -> None:
        """
        Send trade closure result notification to Telegram.
        
        Args:
            trade_data: Trade data dictionary with asset, result, profit, etc.
        """
        result = trade_data.get('result', 'UNKNOWN')
        asset = trade_data.get('asset', 'UNKNOWN')
        profit = trade_data.get('profit', 0)
        entry_price = trade_data.get('entry_price', 0)
        exit_price = trade_data.get('exit_price', 0)
        
        # Emojis y colores según resultado
        if result == 'WIN':
            header = "✅ *GANANCIA EN OPERACIÓN* ✅"
            emoji = "🎯"
        elif result == 'LOSS':
            header = "❌ *PÉRDIDA EN OPERACIÓN* ❌"
            emoji = "⚠️"
        else:
            header = "➖ *OPERACIÓN NEUTRA* ➖"
            emoji = "📊"
        
        message = (
            f"{header}\n\n"
            f"*{asset}*\n"
            f"{emoji} Resultado: *{result}*\n"
            f"📥 Entrada: *{entry_price:.5f}*\n"
            f"📤 Salida: *{exit_price:.5f}*\n"
            f"💰 Ganancia/Pérdida: *{profit:+.4f}*\n"
        )
        
        self.send_telegram_message(message)
    
    def send_daily_summary(self, stats: Optional[Dict[str, Any]]) -> None:
        """
        Send daily trading summary to Telegram.
        
        Args:
            stats: Statistics dictionary with wins, losses, total profit, etc.
        """
        if not stats or stats.get('total', 0) == 0:
            return

        try:
            win_rate = stats.get('win_rate', 0)
            profit = stats.get('total_profit', 0)
            
            message = (
                f"[DAILY SUMMARY]\n\n"
                f"Total Signals: {stats.get('total', 0)}\n"
                f"Wins: {stats.get('wins', 0)}\n"
                f"Losses: {stats.get('losses', 0)}\n"
                f"Draws: {stats.get('draws', 0)}\n\n"
                f"Win Rate: {win_rate:.1f}%\n"
                f"Net Profit: {profit:+.2f}\n"
            )
            self.send_telegram_message(message)
        except Exception as e:
            self.logger.error(f"Error sending daily summary: {e}")