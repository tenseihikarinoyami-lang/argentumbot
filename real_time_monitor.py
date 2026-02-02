"""
Real-Time Asset Monitor - Dynamic Asset Cycling System

Monitors assets by dynamically changing between them and analyzing each one.
Waits for WebSocket data for each asset before analysis.
"""

import threading
import time
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, Callable, List
import queue
from logger_config import setup_logger

logger = setup_logger(__name__)


class RealTimeMonitor: #
    """
    Monitors trading assets by cycling through them dynamically.
    
    Features:
    - Dynamic asset switching (changes chart to each asset)
    - WebSocket confirmation waiting (5+ price updates per asset)
    - Automatic signal detection after asset change
    - Configurable asset rotation
    - Top 10 high-payout assets focus
    """
    
    def __init__(self, broker_capture: Any, config: Dict[str, Any]) -> None:
        """
        Initialize real-time monitor.
        
        Args:
            broker_capture: BrokerCapture instance for market data
            config: Configuration dictionary
        """
        self.broker = broker_capture
        self.config = config
        self.running: bool = False
        self.monitor_thread: Optional[threading.Thread] = None
        self.lock: threading.Lock = threading.Lock()
        self.locked_asset: Optional[str] = None
        self.lock_expiry: Optional[datetime] = None # 🎯 NUEVO: Para bloqueos temporales
        
        # NEW: Reference to active trades dict (will be set by main bot)
        self.active_trades: Optional[Dict[str, datetime]] = None
        
        # NEW: Reference to rotation manager
        self.rotation_manager = None
        
        # Asset tracking
        self.last_update_time: Dict[str, float] = {}
        self.last_candle_close: Dict[str, float] = {}
        self.failed_attempts: Dict[str, int] = {}
        self.max_failures: int = 3
        
        # WebSocket price count tracking (for confirmation)
        self.price_update_count: Dict[str, int] = {}
        self.last_price_per_asset: Dict[str, float] = {}
        
        # Signal queue for async processing
        self.signal_queue: queue.Queue = queue.Queue()
        
        # Callbacks
        self.on_candle_closed: Optional[Callable[[str, Dict[str, Any]], None]] = None
        self.on_data_ready: Optional[Callable[[str, Any], None]] = None
        
        # Asset cycling parameters
        self.min_prices_to_confirm = 5  # Wait for 5 price updates from WebSocket
        self.time_per_asset = 300.0  # 🎯 CRITICAL FIX: Changed from 60 to 300 seconds (5 minutes per asset)
        self.price_check_interval = 0.2  # Check prices every 200ms
        self.analysis_interval = 60.0  # Analyze once per minute during the 5-minute window (5 analyses total)
        
        # Top assets to monitor (by payout)
        self.top_assets = self._get_top_assets()
    
    def set_active_trades_reference(self, active_trades: Dict[str, datetime]) -> None:
        """
        Set reference to the active trades dictionary from main bot.
        This allows the monitor to check if there are open trades before changing assets.
        
        Args:
            active_trades: Dictionary of active trades {asset -> expiration_time}
        """
        self.active_trades = active_trades
        logger.info("[MONITOR] Active trades reference registered - will block asset changes during open trades")
    
    def set_rotation_manager(self, rotation_manager) -> None:
        """
        Set reference to the asset rotation manager.
        
        Args:
            rotation_manager: AssetRotationManager instance
        """
        self.rotation_manager = rotation_manager
        logger.info("[MONITOR] Rotation manager registered - will use rotation logic for asset switching")
    
    def _get_top_assets(self) -> List[str]:
        """
        Get top 5 assets sorted by payout percentage.
        Prioritizes OTC assets with high payouts.
        
        Returns:
            List of top 5 assets
        """
        # Get payout data
        asset_payouts = {}
        for asset in self.config.get('assets', []):
            try:
                payout = self.broker.get_asset_payout(asset)
                if payout is not None:
                    asset_payouts[asset] = payout
            except Exception:
                asset_payouts[asset] = 0
        
        # Filtrar activos con payout >= 85%
        eligible_assets = [(asset, payout) for asset, payout in asset_payouts.items() if payout >= 85]
        
        if not eligible_assets:
            logger.warning("[MONITOR] ⚠️ No se encontraron activos con payout >= 85%. El monitoreo estará en pausa hasta que aparezcan.")
            return []
            
        sorted_assets = sorted(eligible_assets, key=lambda x: x[1], reverse=True)
        
        top_5 = [asset for asset, payout in sorted_assets[:5]]
        
        logger.info(f"[MONITOR] 🎯 Top 5 high-payout assets detected:")
        for i, (asset, payout) in enumerate(sorted_assets[:5], 1):
            logger.info(f"           {i}. {asset}: {payout}% payout")
        
        return top_5
    
    def start(self) -> None:
        """Start real-time monitoring thread."""
        if self.running:
            return
        
        self.running = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        logger.info("[MONITOR] ✅ Real-time monitoring started with ASSET CYCLING")
    
    def stop(self) -> None:
        """Stop monitoring thread."""
        self.running = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5)
        logger.info("[MONITOR] ⛔ Real-time monitoring stopped")
    
    def set_locked_asset(self, asset: Optional[str], duration_minutes: Optional[int] = None) -> None:
        """
        Bloquea el monitor en un activo específico, opcionalmente por una duración determinada.

        Args:
            asset: El activo a bloquear. Si es None, se libera el bloqueo.
            duration_minutes: Si se especifica, el bloqueo expira después de estos minutos.
        """
        with self.lock:
            self.locked_asset = asset
            if asset and duration_minutes:
                self.lock_expiry = datetime.now() + timedelta(minutes=duration_minutes)
                logger.info(f"[LOCK] Monitor bloqueado en '{asset}' hasta {self.lock_expiry.strftime('%H:%M:%S')}.")
            else:
                self.lock_expiry = None # Bloqueo permanente hasta que se libere manualmente
    
    def _normalize_asset_name(self, asset: Optional[str]) -> str:
        if not asset:
            return ""
        cleaned = asset.upper()
        for token in ("(OTC)", "OTC", "-OTC"):
            cleaned = cleaned.replace(token, "")
        return "".join(ch for ch in cleaned if ch.isalnum())
    
    def _assets_match(self, displayed: Optional[str], target: Optional[str]) -> bool:
        if not displayed or not target:
            return False
        return self._normalize_asset_name(displayed) == self._normalize_asset_name(target)
    
    def _monitor_loop(self) -> None:
        """
        Main monitoring loop - cycles through assets dynamically.
        
        Flow:
        1. Change to next asset
        2. Wait for WebSocket to send 5+ prices for that asset
        3. Analyze the asset
        4. Generate signals
        5. Move to next asset
        """
        logger.info("[MONITOR] Starting asset cycling mode...")
        logger.info(f"[MONITOR] Will monitor {len(self.top_assets)} top assets in rotation")
        
        asset_index = 0
        cycle_count = 0
        
        while self.running:
            try:
                # 🎯 FIX: Lógica de bloqueo de activo
                # Si hay un activo bloqueado (porque hay una señal notificada activa),
                # el monitor se quedará en ese activo y lo re-analizará.
                with self.lock:
                    locked_asset = self.locked_asset
                    # 🎯 NUEVO: Verificar si el bloqueo temporal ha expirado
                    if self.lock_expiry and datetime.now() > self.lock_expiry:
                        logger.info(f"[LOCK] Bloqueo temporal para '{self.locked_asset}' ha expirado. Reanudando ciclo.")
                        self.set_locked_asset(None) # Use setter to clear
                        self.lock_expiry = None
                        locked_asset = None


                if locked_asset:
                    current_asset = locked_asset
                    asset_locked = True
                else:
                    # Si no hay bloqueo, continuar con el ciclo normal de rotación.
                    self.top_assets = self._get_top_assets()
                    if not self.top_assets:
                        time.sleep(60)
                        continue
                    current_asset = self.top_assets[asset_index % len(self.top_assets)]
                    cycle_count += 1
                    asset_locked = False

                if asset_locked:
                    # 🎯 FIX: Lógica de bloqueo más robusta.
                    # 1. Asegurar que el gráfico SIEMPRE esté en el activo bloqueado.
                    logger.info(f"[LOCK] Operación activa en {current_asset}. Manteniendo gráfico y re-analizando...")
                    current_chart = self.broker.get_current_chart_asset()

                    if not self._assets_match(current_chart, current_asset):
                        logger.warning(f"[LOCK] El gráfico ({current_chart}) no coincide. Forzando cambio a {current_asset}.")
                        change_success = self._change_to_asset(current_asset)
                        if not change_success:
                            logger.error(f"[LOCK] ❌ No se pudo cambiar el gráfico a {current_asset}. Reintentando en 2s.")
                            time.sleep(2)
                            continue

                    # 2. Analizar el activo bloqueado.
                    self._analyze_asset(current_asset)
                    time.sleep(2) # Pausa de 2 segundos en modo bloqueo para no sobrecargar.
                else:
                    # Modo de rotación normal - 🎯 FIXED: 60 second focused monitoring
                    logger.info(f"\n[CYCLE {cycle_count}] ➡️ Rotando a: {current_asset}")
                    logger.info(f"[CYCLE {cycle_count}] [1/3] Changing asset...")
                    change_success = self._change_to_asset(current_asset)
                    if not change_success:
                        logger.warning(f"[CYCLE {cycle_count}] ⚠️ Asset change failed, skipping")
                        asset_index += 1
                        continue
                    
                    logger.info(f"[CYCLE {cycle_count}] [2/3] Waiting for WebSocket data...")
                    self._wait_for_websocket_data(current_asset)
                    
                    logger.info(f"[CYCLE {cycle_count}] [3/3] ⏱️  Focused analysis phase (60 seconds)...")
                    # 🎯 FIXED: Focus on this asset for 60 seconds with periodic analysis
                    self._focused_monitoring_phase(current_asset, cycle_count)
                    
                    logger.info(f"[CYCLE {cycle_count}] ✅ Cycle complete - Moving to next asset in {self.time_per_asset}s")
                    asset_index += 1

            except Exception as e:
                logger.error(f"[MONITOR] Error in monitor loop: {e}")
                time.sleep(1)
    
    def _change_to_asset(self, asset: str) -> bool:
        """
        Change the trading chart to display this asset.
        IMPROVED: Waits if there are active trades to avoid disrupting them.
        
        Args:
            asset: Asset name to switch to
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Check if there are active trades - if so, wait or skip
            if self.active_trades:
                now = datetime.now()
                active_trading_assets = [
                    (a, (exp - now).total_seconds())
                    for a, exp in self.active_trades.items()
                    if exp > now
                ]
                
                if active_trading_assets:
                    logger.info(f"[CHANGE-ASSET] ⏳ Waiting for active trades to complete before changing to {asset}")
                    logger.info(f"[CHANGE-ASSET] Active trades: {', '.join([f'{a}({t:.1f}s)' for a, t in active_trading_assets])}")
                    
                    # Don't change asset while trades are open - return False to skip this cycle
                    return False
            
            logger.info(f"[CHANGE-ASSET] Initiating change to {asset}...")
            success = self.broker.change_asset_on_chart(asset)
            
            if success:
                logger.info(f"✅ [CHANGE-ASSET] Successfully changed to {asset}")
                # Reset price tracking for this asset
                self.price_update_count[asset] = 0
                self.last_price_per_asset[asset] = None
                return True
            else:
                logger.warning(f"⚠️ [CHANGE-ASSET] Failed to change to {asset}")
                return False
                
        except Exception as e:
            logger.error(f"[CHANGE-ASSET] Error changing to {asset}: {e}")
            return False
    
    def _wait_for_websocket_data(self, asset: str) -> None:
        """
        Wait for WebSocket to send confirmed price data for this asset.
        Waits until we get at least 5 price updates OR timeout after 8 seconds.
        
        Args:
            asset: Asset to wait for
        """
        logger.info(f"[WS-WAIT] Waiting for WebSocket data for {asset}...")
        
        start_time = time.time()
        prices_received = 0
        
        while time.time() - start_time < self.time_per_asset and self.running:
            try:
                # Get current price
                price = self.broker.get_current_price(asset)
                
                if price is not None:
                    last_price = self.last_price_per_asset.get(asset)
                    
                    # Check if this is a new price
                    if last_price is None or price != last_price:
                        prices_received += 1
                        self.last_price_per_asset[asset] = price
                        self.price_update_count[asset] = prices_received
                        
                        logger.info(f"📊 [WS-WAIT] Price #{prices_received}: {asset} = {price}")
                        
                        # Confirmed! We have enough data
                        if prices_received >= self.min_prices_to_confirm:
                            logger.info(f"✅ [WS-WAIT] Confirmed {prices_received} prices for {asset}")
                            self.last_candle_close[asset] = price
                            self.last_update_time[asset] = time.time()
                            return
                
                time.sleep(self.price_check_interval)
                
            except Exception as e:
                logger.warning(f"[WS-WAIT] Error waiting for data: {e}")
                time.sleep(self.price_check_interval)
        
        logger.warning(f"⚠️ [WS-WAIT] Timeout waiting for {asset} (got {prices_received} prices)")
    
    def _focused_monitoring_phase(self, asset: str, cycle_count: int) -> None:
        """
        🎯 NEW: Focused 60-second monitoring of a single asset.
        
        This method ensures:
        1. Monitor stays on this asset for exactly 60 seconds
        2. Multiple analyses happen within those 60 seconds
        3. Other assets are IGNORED during this period
        4. Only signals for THIS asset are generated
        
        Args:
            asset: Asset to monitor
            cycle_count: Current cycle number
        """
        logger.info(f"[FOCUS] 🎯 Starting 5-minute focused phase on {asset}")
        
        start_time = time.time()
        analysis_count = 0
        last_analysis_time = start_time
        
        while time.time() - start_time < self.time_per_asset and self.running:
            try:
                current_time = time.time()
                elapsed = current_time - start_time
                time_remaining = self.time_per_asset - elapsed
                
                # Perform analysis every 3 seconds during the 60-second window
                if current_time - last_analysis_time >= self.analysis_interval:
                    analysis_count += 1
                    logger.info(f"[FOCUS] [{analysis_count}] Analyzing {asset} - {elapsed:.1f}s elapsed (⏱️  {time_remaining:.1f}s remaining)")
                    
                    self._analyze_asset(asset)
                    last_analysis_time = current_time
                
                # Small sleep to avoid CPU spinning
                time.sleep(0.5)
                
            except Exception as e:
                logger.error(f"[FOCUS] Error during focused monitoring of {asset}: {e}")
                time.sleep(1)
        
        logger.info(f"[FOCUS] ✅ 5-minute focused phase complete on {asset} ({analysis_count} analyses performed)")
    
    def _analyze_asset(self, asset: str) -> None:
        """
        Analyze the asset after WebSocket data is confirmed.
        
        Args:
            asset: Asset to analyze
        """
        try:
            logger.info(f"[ANALYSIS] [1/5] Getting price for {asset}...")
            logger.debug(f"[ANALYSIS] DEBUG: Requested asset type = {type(asset)}, value = '{asset}'")
            
            # Get current price
            price = self.broker.get_current_price(asset)
            logger.debug(f"[ANALYSIS] DEBUG: get_current_price() returned: {price} (type: {type(price)})")
            
            if price is None:
                logger.warning(f"[ANALYSIS] ❌ [1/5] Cannot analyze {asset}: no price data")
                logger.debug(f"[ANALYSIS] DEBUG: Will return early from _analyze_asset")
                return
            
            logger.info(f"[ANALYSIS] ✓ [1/5] Got price: {price}")
            logger.info(f"[ANALYSIS] [2/5] Getting dataframe for {asset}...")
            
            # Get dataframe for technical analysis (1-minute timeframe)
            df = self.broker.get_dataframe(asset, 1, source_tag="[ANALYSIS]")
            
            logger.info(f"[ANALYSIS] [3/5] Dataframe result: {df is not None}, empty={df.empty if df is not None else 'N/A'}")
            
            if df is None or df.empty:
                logger.warning(f"[ANALYSIS] ❌ [3/5] No dataframe available for {asset}")
                return
            
            logger.info(f"[ANALYSIS] [4/5] Checking candle count: {len(df)}/20...")
            if len(df) < 20:
                logger.warning(f"[ANALYSIS] ❌ [4/5] Insufficient candles for {asset} (got {len(df)}, need 20+)")
                return
            
            logger.info(f"[ANALYSIS] ✓ [4/5] Got {len(df)} candles for {asset}")
            
            # Trigger analysis callback with dataframe
            logger.info(f"[ANALYSIS] [5/5] Calling on_candle_closed callback...")
            if self.on_candle_closed:
                self.on_candle_closed(asset, {
                    'price': price,
                    'timestamp': datetime.now(),
                    'market_type': 'otc' if '_otc' in asset.lower() else 'forex',
                    'dataframe': df
                })
                logger.info(f"✅ [ANALYSIS] ✓ [5/5] Callback executed for {asset}")
            else:
                logger.warning(f"[ANALYSIS] ❌ [5/5] on_candle_closed callback NOT SET for {asset}")
            
            logger.info(f"✅ [ANALYSIS] Analysis complete for {asset}")
            
        except Exception as e:
            logger.error(f"[ANALYSIS] ❌ Error analyzing {asset}: {e}")
            import traceback
            logger.error(traceback.format_exc())
    
    def _check_assets(self, assets: List[str], market_type: str) -> None:
        """
        Legacy method for compatibility (not used in new cycling mode).
        """
        pass
    
    def _check_assets_and_filter(self, assets: List[str], market_type: str) -> List[str]:
        """
        Legacy method for compatibility (not used in new cycling mode).
        """
        return []
    
    def _handle_failed_attempt(self, asset: str) -> None:
        """Handle failed data retrieval attempt."""
        self.failed_attempts[asset] = self.failed_attempts.get(asset, 0) + 1
        
        if self.failed_attempts[asset] >= self.max_failures:
            logger.warning(f"[MONITOR] ⚠️ {asset} failed {self.max_failures} times")
            self.failed_attempts[asset] = 0
    
    def get_queued_signals(self) -> List[Dict[str, Any]]:
        """
        Get all queued signals from detection queue.
        
        Returns:
            List of signal dictionaries
        """
        signals = []
        while not self.signal_queue.empty():
            try:
                signals.append(self.signal_queue.get_nowait())
            except queue.Empty:
                break
        return signals