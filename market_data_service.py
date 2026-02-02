"""
Market Data Service - Unified market data aggregation from multiple sources
Automatically prioritizes data sources to avoid anti-bot detection
"""

import pandas as pd
import json
import time
from typing import Optional, Dict, List, Any
from datetime import datetime
from data_interceptor import DataInterceptor, WebSocketInterceptor
import logging

logger = logging.getLogger(__name__)


class MarketDataService:
    """
    Centralized market data service that:
    1. Listens to network traffic (passive interception)
    2. Listens to WebSocket (passive listening)
    3. Caches data for fast access
    4. Minimizes broker interaction
    """
    
    def __init__(self):
        self.interceptor = DataInterceptor()
        self.ws_listener = WebSocketInterceptor()
        self.local_cache: Dict[str, Dict[str, Any]] = {}
        self.cache_timestamps: Dict[str, float] = {}
        self.cache_ttl = 60  # Cache valid for 60 seconds
        self.fallback_sources = {
            'polygon': 'https://api.polygon.io',
            'finnhub': 'https://finnhub.io/api/v1',
            'alpha_vantage': 'https://www.alphavantage.co',
        }
        
        logger.info("[MDS] Market Data Service initialized - Anti-bot mode active")
    
    async def initialize(self, page):
        """Initialize passive data capture"""
        logger.info("   🚀 [MDS] Inicializando servicio de datos de mercado...")
        
        # Validar página
        if not page or not hasattr(page, 'route'):
            logger.info("   ❌ [MDS] PÁGINA INVÁLIDA - No se puede inicializar servicio")
            return False
        
        # Setup network interception
        try:
            interceptor_ok = await self.interceptor.setup_interception(page)
            if not interceptor_ok:
                logger.info("   ⚠️ [MDS] Interceptor de red falló, continuando con WebSocket...")
        except Exception as e:
            logger.info(f"   ⚠️ [MDS] Error en interceptor: {e}")
        
        # Setup WebSocket listening
        try:
            await self.ws_listener.setup_websocket_listener(page)
        except Exception as e:
            logger.info(f"   ⚠️ [MDS] Error al setup WebSocket listener: {e}")
        
        logger.info("   ✅ [MDS] Servicio listo. Capturando datos de forma PASIVA...\n")
        return True
    
    def get_candles(self, asset: str, timeframe: int = 1, max_age_seconds: int = 60) -> Optional[pd.DataFrame]:
        """
        Get candles from cache (or fetch if cache is stale).
        
        Priority:
        1. WebSocket data (MOST RECENT - real-time)
        2. Intercepted data (network traffic)
        3. Local cache
        4. Return None (trigger fallback to simulation)
        """
        # CRÍTICO: Normalizar el nombre del activo para coincidencia de caché
        normalized_asset = WebSocketInterceptor.normalize_asset_name(asset)
        cache_key = f"{asset}_{timeframe}"
        now = time.time()
        
        # 🎯 Check WebSocket data FIRST (most recent real-time data)
        if normalized_asset in self.ws_listener.candles_cache and self.ws_listener.candles_cache[normalized_asset]:
            last_update = self.ws_listener.last_update.get(normalized_asset, datetime.now())
            age = (datetime.now() - last_update).total_seconds()
            
            if age < max_age_seconds:
                candles = self.ws_listener.candles_cache[normalized_asset]
                logger.info(f"   🔊 [MDS] WebSocket real-time para {asset} ({len(candles)} velas, edad: {age:.0f}s)")
                return self._format_candles(candles)
        
        # Check if we have fresh intercepted data
        if normalized_asset in self.interceptor.candles_cache:
            last_update = self.interceptor.last_update.get(normalized_asset, datetime.now())
            age = (datetime.now() - last_update).total_seconds()
            
            if age < max_age_seconds:
                logger.info(f"   📡 [MDS] Datos interceptados para {asset} (edad: {age:.0f}s)")
                return self._format_candles(self.interceptor.candles_cache[normalized_asset])
        
        # Check WebSocket raw data (fallback)
        if self.ws_listener.ws_data.get('ohlc'):
            logger.info(f"   🔊 [MDS] WebSocket fallback para {asset}")
            return self._format_candles(self.ws_listener.ws_data['ohlc'])
        
        # Check local cache
        if cache_key in self.local_cache:
            age = now - self.cache_timestamps.get(cache_key, 0)
            if age < max_age_seconds:
                logger.info(f"   💾 [MDS] Cache local para {asset} (edad: {age:.0f}s)")
                return self.local_cache[cache_key]
        
        return None
    
    def get_price(self, asset: str) -> Optional[float]:
        """Get current price from intercepted or WebSocket data"""
        # CRÍTICO: Normalizar el nombre del activo para coincidencia de caché
        normalized_asset = WebSocketInterceptor.normalize_asset_name(asset)
        
        # Intentar primero WebSocket (real-time)
        if normalized_asset in self.ws_listener.quotes_cache:
            return self.ws_listener.quotes_cache.get(normalized_asset)
        
        # Fallback a interceptor (HTTP requests)
        return self.interceptor.quotes_cache.get(normalized_asset)
    
    def get_payout(self, asset: str) -> Optional[float]:
        """Get payout from intercepted or WebSocket data"""
        # CRÍTICO: Normalizar el nombre del activo para coincidencia de caché
        normalized_asset = WebSocketInterceptor.normalize_asset_name(asset)
        
        # Intentar primero WebSocket (real-time)
        if normalized_asset in self.ws_listener.payouts_cache:
            return self.ws_listener.payouts_cache.get(normalized_asset)
        
        # Fallback a interceptor (HTTP requests)
        return self.interceptor.payouts_cache.get(normalized_asset)
    
    def _format_candles(self, raw_data: List[Dict]) -> pd.DataFrame:
        """Format raw candles to DataFrame"""
        try:
            df = pd.DataFrame(raw_data)
            
            # Normalizar nombres de columnas
            df.columns = df.columns.str.lower()
            required_cols = {'open', 'high', 'low', 'close'}
            
            if not required_cols.issubset(set(df.columns)):
                # Intentar mapeo automático
                for old, new in [('o', 'open'), ('h', 'high'), ('l', 'low'), ('c', 'close')]:
                    if old in df.columns and new not in df.columns:
                        df[new] = df[old]
            
            return df[list(required_cols) + [c for c in df.columns if c not in required_cols]]
        
        except Exception as e:
            logger.error(f"Error formatting candles: {e}")
            return None
    
    def cache_candles(self, asset: str, df: pd.DataFrame, timeframe: int = 1):
        """Cache candles locally"""
        cache_key = f"{asset}_{timeframe}"
        self.local_cache[cache_key] = df
        self.cache_timestamps[cache_key] = time.time()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get interceptor stats"""
        return {
            'intercepted_requests': self.interceptor.intercepted_requests,
            'cached_assets': len(self.interceptor.candles_cache),
            'cached_quotes': len(self.interceptor.quotes_cache),
            'cached_payouts': len(self.interceptor.payouts_cache),
        }


# Singleton instance
_market_data_service: Optional[MarketDataService] = None


def get_market_data_service() -> MarketDataService:
    """Get or create singleton instance"""
    global _market_data_service
    if _market_data_service is None:
        _market_data_service = MarketDataService()
    return _market_data_service


def initialize_market_data_service(page) -> MarketDataService:
    """Initialize and return market data service"""
    import asyncio
    service = get_market_data_service()
    asyncio.run_coroutine_threadsafe(service.initialize(page), asyncio.get_event_loop())
    return service
