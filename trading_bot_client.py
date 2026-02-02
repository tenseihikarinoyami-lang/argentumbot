"""
Trading Bot Python Client Library

A comprehensive client library for interacting with the Trading Bot API.
Provides convenient abstractions over HTTP endpoints with error handling,
retry logic, and type hints for all operations.

Example:
    >>> client = TradingBotClient("http://localhost:5000")
    >>> signals = client.get_signals(limit=10)
    >>> status = client.health_check()
"""

from __future__ import annotations

import logging
from typing import Optional, List, Dict, Any, TypedDict, Literal, Union
from datetime import datetime
import json
import time
from urllib.parse import urljoin
from enum import Enum

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


# Configure logging
logger = logging.getLogger(__name__)


# Type definitions
class SignalData(TypedDict, total=False):
    """Trading signal data structure"""
    id: int
    asset: str
    signal_type: Literal["BUY", "SELL", "HOLD"]
    confidence: float
    timestamp: str
    indicators: Dict[str, Any]
    recommendation: str


class HealthStatus(TypedDict, total=False):
    """Health check response structure"""
    status: Literal["healthy", "degraded", "unhealthy"]
    timestamp: str
    version: str
    services: Dict[str, str]


class SignalType(str, Enum):
    """Signal type enumeration"""
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


class ErrorHandler:
    """Centralized error handling"""

    class TradingBotError(Exception):
        """Base exception for Trading Bot API errors"""
        pass

    class ConnectionError(TradingBotError):
        """Connection to Trading Bot failed"""
        pass

    class ValidationError(TradingBotError):
        """Request validation failed"""
        pass

    class NotFoundError(TradingBotError):
        """Resource not found"""
        pass

    class ServerError(TradingBotError):
        """Server error occurred"""
        pass

    @staticmethod
    def handle_response(response: requests.Response) -> Dict[str, Any]:
        """Handle API response with error checking"""
        try:
            if response.status_code == 404:
                raise ErrorHandler.NotFoundError(f"Resource not found: {response.url}")
            elif response.status_code == 400:
                raise ErrorHandler.ValidationError(f"Invalid request: {response.text}")
            elif response.status_code >= 500:
                raise ErrorHandler.ServerError(f"Server error: {response.status_code}")
            elif response.status_code >= 400:
                raise ErrorHandler.TradingBotError(f"API error: {response.status_code}")
            
            return response.json() if response.content else {}
        except requests.JSONDecodeError as e:
            raise ErrorHandler.TradingBotError(f"Invalid JSON response: {e}")


class TradingBotClient:
    """
    Official Python client for Trading Bot API
    
    Provides methods for interacting with all API endpoints with built-in
    retry logic, connection pooling, and comprehensive error handling.
    
    Args:
        base_url: Base URL of Trading Bot API (default: http://localhost:5000)
        timeout: Request timeout in seconds (default: 30)
        max_retries: Maximum number of retries (default: 3)
        verify_ssl: Whether to verify SSL certificates (default: True)
    
    Attributes:
        base_url: Base URL of the API
        session: Requests session with configured retries
    """

    def __init__(
        self,
        base_url: str = "http://localhost:5000",
        timeout: int = 30,
        max_retries: int = 3,
        verify_ssl: bool = True
    ) -> None:
        """Initialize Trading Bot client"""
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self.verify_ssl = verify_ssl
        
        # Configure session with retry strategy
        self.session = requests.Session()
        retry_strategy = Retry(
            total=max_retries,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            method_whitelist=["HEAD", "GET", "OPTIONS"]
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        
        logger.info(f"Trading Bot Client initialized: {self.base_url}")

    def _make_request(
        self,
        method: str,
        endpoint: str,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Make HTTP request with error handling
        
        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint path
            **kwargs: Additional arguments to pass to requests
        
        Returns:
            Response JSON as dictionary
        
        Raises:
            ErrorHandler.TradingBotError: Various API errors
        """
        url = urljoin(self.base_url, endpoint)
        
        try:
            logger.debug(f"{method} {url}")
            response = self.session.request(
                method,
                url,
                timeout=self.timeout,
                verify=self.verify_ssl,
                **kwargs
            )
            return ErrorHandler.handle_response(response)
        except requests.ConnectionError as e:
            raise ErrorHandler.ConnectionError(f"Failed to connect: {e}")
        except requests.Timeout as e:
            raise ErrorHandler.ConnectionError(f"Request timeout: {e}")

    # ==================== Signals API ====================

    def get_signals(
        self,
        limit: int = 100,
        signal_type: Optional[SignalType] = None,
        asset: Optional[str] = None
    ) -> List[SignalData]:
        """
        Get all trading signals with optional filtering
        
        Args:
            limit: Maximum number of signals to return (1-1000, default: 100)
            signal_type: Filter by signal type (BUY, SELL, HOLD)
            asset: Filter by asset symbol
        
        Returns:
            List of signal dictionaries
        
        Example:
            >>> client = TradingBotClient()
            >>> signals = client.get_signals(limit=10, signal_type=SignalType.BUY)
            >>> for signal in signals:
            ...     print(f"{signal['asset']}: {signal['signal_type']}")
        """
        params = {'limit': min(limit, 1000)}
        if signal_type:
            params['signal_type'] = signal_type.value
        if asset:
            params['asset'] = asset
        
        result = self._make_request('GET', '/signals', params=params)
        return result if isinstance(result, list) else []

    def get_signal(self, signal_id: int) -> SignalData:
        """
        Get specific signal by ID
        
        Args:
            signal_id: Signal ID
        
        Returns:
            Signal dictionary
        
        Raises:
            ErrorHandler.NotFoundError: Signal not found
        """
        return self._make_request('GET', f'/signals/{signal_id}')

    def analyze_asset(
        self,
        asset: str,
        period: str = "1d",
        indicators: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Analyze asset and generate trading signal
        
        Args:
            asset: Asset symbol (e.g., "AAPL", "BTCUSD")
            period: Time period ("1d", "1w", "1m")
            indicators: Specific indicators to calculate
        
        Returns:
            Analysis result with signal and indicators
        
        Example:
            >>> result = client.analyze_asset("AAPL", period="1d")
            >>> print(f"Signal: {result['signal']['signal_type']}")
            >>> print(f"Confidence: {result['signal']['confidence']:.2%}")
        """
        payload = {
            'asset': asset,
            'period': period
        }
        if indicators:
            payload['indicators'] = indicators
        
        return self._make_request('POST', '/signals/analyze', json=payload)

    # ==================== Indicators API ====================

    def get_indicators(
        self,
        asset: str,
        period: str = "1d"
    ) -> Dict[str, Any]:
        """
        Get technical indicators for an asset
        
        Args:
            asset: Asset symbol
            period: Time period ("1d", "1w", "1m")
        
        Returns:
            Dictionary of indicators
        """
        params = {'asset': asset, 'period': period}
        return self._make_request('GET', '/indicators', params=params)

    # ==================== Configuration API ====================

    def get_config(self) -> Dict[str, Any]:
        """
        Get current system configuration
        
        Returns:
            Configuration dictionary
        """
        return self._make_request('GET', '/config')

    def update_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Update system configuration
        
        Args:
            config: Configuration dictionary
        
        Returns:
            Updated configuration
        """
        return self._make_request('POST', '/config', json=config)

    # ==================== Statistics API ====================

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get system statistics and performance metrics
        
        Returns:
            Statistics dictionary with:
            - total_signals: Total signals generated
            - signals_today: Signals generated today
            - buy_signals: Count of BUY signals
            - sell_signals: Count of SELL signals
            - accuracy: Signal accuracy percentage
            - system_uptime_hours: Hours system has been running
        
        Example:
            >>> stats = client.get_statistics()
            >>> print(f"Total signals: {stats['total_signals']}")
            >>> print(f"Accuracy: {stats['accuracy']:.1%}")
        """
        return self._make_request('GET', '/statistics')

    # ==================== Health & Monitoring ====================

    def health_check(self) -> HealthStatus:
        """
        Check API health status
        
        Returns:
            Health status dictionary with component status
        
        Raises:
            ErrorHandler.ConnectionError: API is down
        
        Example:
            >>> status = client.health_check()
            >>> if status['status'] == 'healthy':
            ...     print("System is healthy")
        """
        return self._make_request('GET', '/health')

    def get_metrics(self) -> str:
        """
        Get Prometheus metrics
        
        Returns:
            Metrics in Prometheus text format
        """
        response = self.session.get(
            urljoin(self.base_url, '/metrics'),
            timeout=self.timeout,
            verify=self.verify_ssl
        )
        return response.text if response.status_code == 200 else ""

    # ==================== Utility Methods ====================

    def wait_for_healthy(
        self,
        max_wait: int = 60,
        check_interval: int = 2
    ) -> bool:
        """
        Wait for API to become healthy
        
        Args:
            max_wait: Maximum seconds to wait
            check_interval: Seconds between checks
        
        Returns:
            True if API became healthy, False if timeout
        
        Example:
            >>> if client.wait_for_healthy():
            ...     print("API is ready")
            ... else:
            ...     print("API failed to become healthy")
        """
        start_time = time.time()
        
        while time.time() - start_time < max_wait:
            try:
                status = self.health_check()
                if status.get('status') == 'healthy':
                    return True
            except ErrorHandler.TradingBotError:
                pass
            
            time.sleep(check_interval)
        
        return False

    def close(self) -> None:
        """Close session and cleanup"""
        self.session.close()
        logger.info("Trading Bot Client closed")

    def __enter__(self) -> TradingBotClient:
        """Context manager entry"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Context manager exit"""
        self.close()


class TradingBotStreamingClient(TradingBotClient):
    """Extended client with streaming capabilities"""

    def stream_signals(
        self,
        asset: Optional[str] = None,
        callback=None
    ) -> None:
        """
        Stream trading signals (placeholder for WebSocket implementation)
        
        Args:
            asset: Filter by asset (optional)
            callback: Function to call with each signal
        """
        # TODO: Implement WebSocket streaming
        logger.warning("Streaming not yet implemented")


# Example usage and testing
if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # Example 1: Basic client usage
    print("=" * 50)
    print("Trading Bot Client Example")
    print("=" * 50)

    try:
        with TradingBotClient("http://localhost:5000") as client:
            # Health check
            print("\n1. Health Check:")
            try:
                status = client.health_check()
                print(f"   Status: {status.get('status')}")
            except Exception as e:
                print(f"   Error: {e}")

            # Get signals
            print("\n2. Get Recent Signals:")
            try:
                signals = client.get_signals(limit=5)
                for signal in signals[:3]:
                    print(f"   {signal.get('asset')}: {signal.get('signal_type')} "
                          f"({signal.get('confidence'):.2%})")
            except Exception as e:
                print(f"   Error: {e}")

            # Get statistics
            print("\n3. System Statistics:")
            try:
                stats = client.get_statistics()
                print(f"   Total signals: {stats.get('total_signals')}")
                print(f"   Today: {stats.get('signals_today')}")
            except Exception as e:
                print(f"   Error: {e}")

    except Exception as e:
        logger.error(f"Client error: {e}")