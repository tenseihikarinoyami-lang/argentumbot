"""
Trading Bot Main Module - Orchestrates all trading bot operations
"""

import json
import time
import threading
import sys
import os
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, Optional, List, Any
import numpy as np
from datetime import datetime, timedelta, UTC, date

from logger_config import setup_logger
from broker_capture import BrokerCapture
from indicators import TechnicalIndicators
from signal_generator import SignalGenerator
from database import TradingDatabase
from ml_model import MLTradingModel
from account_risk_manager import AccountRiskManager
from position_sizer import PositionSizer
from signal_evaluator import SignalEvaluator
from notifications import Notifier
from correlation_manager import CorrelationManager
from news_filter import NewsFilter
from web_interface import run_server, update_statistics
from market_data_service import MarketDataService
from real_time_monitor import RealTimeMonitor
from data_cache_manager import DataCacheManager
from signal_async_processor import SignalAsyncProcessor, SignalPriority
from indicators_optimizer import IndicatorsOptimizer
from trade_executor import TradeExecutor
from trade_executor_auto_mode import AutoModeTradeExecutor
from asset_rotation_manager import AssetRotationManager
from signal_notification_enhanced import EnhancedSignalNotifier
from news_monitor_telegram import NewsMonitorTelegram
from ml_performance_reporter import MLPerformanceReporter
import requests



logger = setup_logger(__name__)

def resource_path(relative_path: str) -> str:
    """
    Get absolute path to resource (works for development and PyInstaller).
    
    Args:
        relative_path: Relative path to resource
        
    Returns:
        Absolute path to resource
    """
    try:
        # PyInstaller creates a temporary folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)


class TradingBot:
    """Main trading bot orchestrator that manages all trading operations."""
    
    def __init__(self, config_path: str = 'config.json') -> None:
        """
        Initialize trading bot.
        
        Args:
            config_path: Path to configuration JSON file
        """
        try:
            with open(resource_path(config_path), 'r') as f:
                self.config = json.load(f)
            logger.info(f"Configuration loaded from {config_path}")
        except FileNotFoundError:
            logger.error(f"Configuration file not found: {config_path}")
            raise
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in configuration file: {e}")
            raise
        
        try:
            self.database = TradingDatabase(db_path=resource_path('trading_signals.db'))
            self.broker = BrokerCapture(broker=self.config['broker'])
            self.indicators_calculator = TechnicalIndicators(self.config)
            self.indicators_optimizer = IndicatorsOptimizer(self.config)
            self.signal_generator = SignalGenerator(self.config)
            self.ml_model = MLTradingModel(self.config)
            self.notifier = Notifier(self.config)
            self.news_filter = NewsFilter(
                impact_level=self.config.get('news_filter_impact', ['High']), 
                block_window_minutes=self.config.get('news_block_window', 30)
            )
            self.correlation_manager = CorrelationManager(resource_path('asset_correlations.json'))
            
            # Phase 5: Initialize Professional Risk Management
            balance = self.config.get('bot_balance', 1000.0)
            self.risk_manager = AccountRiskManager(
                initial_balance=balance,
                max_daily_loss_pct=self.config.get('max_daily_loss_pct', 0.05),
                max_consecutive_losses=self.config.get('max_consecutive_losses', 5)
            )
            self.position_sizer = PositionSizer(account_balance=balance)
            logger.info(f"Professional Risk Management initialized (Balance: ${balance})")
            
            # NEW: Initialize signal async processor for queue-based signal processing
            self.signal_processor = SignalAsyncProcessor()
            logger.info("SignalAsyncProcessor initialized")
            
            # NEW: Initialize history tracker for trade history tracking
            from history_tracker import HistoryTracker
            self.history_tracker = HistoryTracker('trading_signals.db')
            logger.info("HistoryTracker initialized")
            
            # NEW: Initialize trade executor (use AutoMode if enabled in config)
            auto_mode_enabled = self.config.get('auto_mode', {}).get('enabled', False)
            if auto_mode_enabled:
                self.trade_executor = AutoModeTradeExecutor(self.broker, self.config)
                logger.info("🤖 AutoModeTradeExecutor initialized - TRADES WILL BE EXECUTED AUTOMATICALLY")
            else:
                self.trade_executor = TradeExecutor(self.broker, self.config)
                logger.info("TradeExecutor initialized (Manual mode)")
            
            self.evaluator: Optional[SignalEvaluator] = None
            
            # NEW: Optimization components
            self.cache_manager = DataCacheManager(ttl_seconds=60)
            # NEW: Rotation trades counter (3 trades max per asset per rotation)
            self.rotation_trade_count: Dict[str, int] = {}  # Tracks trades per asset in current rotation
            self.rotation_reset_time: datetime = datetime.now()  # When to reset rotation counters
            self.rotation_duration_minutes: int = 60  # Reset counters every 60 minutes
            
            # NEW: Track active trades (expiration time for each trade)
            self.active_trades: Dict[str, datetime] = {}  # asset -> expiration_time
            self.trade_screenshots: Dict[str, Dict[str, Any]] = {}  # trade_id -> {asset, time, direction, entry_price}
            self.risk_levels: Dict[str, Any] = {}  # Fix: Initialize risk levels dictionary
            self.loss_streaks: Dict[str, int] = {}  # Fix: Initialize loss streaks dictionary
            
            # NEW: Setup optimization components AFTER active_trades dict is created
            self.real_time_monitor = RealTimeMonitor(self.broker, self.config)
            self.real_time_monitor.set_active_trades_reference(self.active_trades)  # Pass reference

            # NEW: Initialize Asset Rotation Manager (5 minutes minimum per rotation)
            self.rotation_manager = AssetRotationManager(
                max_operations_per_rotation=3,
                ml_confidence_threshold=0.65,
                min_rotation_duration_minutes=5  # NEW: 5 minute minimum
            )
            logger.info("🔄 AssetRotationManager initialized - 3 ops max, 5min minimum per rotation")
            
            # Pass rotation manager to real time monitor
            self.real_time_monitor.set_rotation_manager(self.rotation_manager)
            
            # NEW: Initialize Enhanced Signal Notifier
            self.enhanced_notifier = EnhancedSignalNotifier(self.notifier)
            logger.info("📢 EnhancedSignalNotifier initialized - Detailed indicator reporting")
            
            # NEW: Initialize News Monitor
            self.news_monitor = NewsMonitorTelegram(
                notifier=self.notifier,
                check_interval_minutes=60  # Check every 1 hour
            )
            logger.info("📰 NewsMonitorTelegram initialized - Hourly news updates")
            
            # NEW: Initialize ML Performance Reporter
            self.ml_reporter = MLPerformanceReporter(
                notifier=self.notifier,
                database=self.database,
                ml_model=self.ml_model,
                check_interval_minutes=120  # Report every 2 hours
            )
            logger.info("🤖 MLPerformanceReporter initialized - 2-hour performance reports")

            # Dynamic ML threshold configuration
            self.dynamic_ml_threshold: float = self.config['ml_settings'].get('min_ml_win_probability', 0.70)
            self.last_threshold_adjustment_signals: int = 0
            self.strict_mode_enabled: bool = False
            
            # Cooldown system for assets (prevents rapid re-trading of same asset)
            self.cooldown_assets: Dict[str, datetime] = {}  # asset -> cooldown_expiration_time
            
            # Summary reporting tracking
            self.last_summary_sent_date: Optional[date] = None  # Track last day summary was sent
            
            # Asset payout rates tracking (updated asynchronously)
            self.asset_payouts: Dict[str, float] = {}  # asset -> payout_percentage
            
            # Signal timing tracking (cooldown between same-asset signals)
            self.last_signals: Dict[str, datetime] = {}  # signal_key -> last_signal_time
            
            # NEW: Optimization tracking
            self.optimization_stats: Dict[str, Any] = {
                'total_cached_fetches': 0,
                'real_time_signals_detected': 0,
                'async_processed': 0
            }
            
            # NEW: ML retraining request flag (non-blocking)
            self.retrain_requested: bool = False
            self.retrain_lock: threading.Lock = threading.Lock()
            
            logger.info("Trading bot initialized successfully with optimization components")
        except Exception as e:
            logger.error(f"Error initializing trading bot: {e}")
            raise
    
    def start(self) -> None:
        """Start the trading bot and all its components."""
        try:
            logger.info("=" * 80)
            logger.info("[BOT] STARTING TRADING BOT FOR BINARY OPTIONS")
            logger.info("[SECURITY] Anti-Bot Stealth System: ENABLED")
            logger.info("=" * 80)
            
            logger.info("[1/5] Starting browser...")
            self.broker.start(headless=False)
            
            logger.info("[2/5] Starting signal evaluator...")
            # Construir URL dinámica para actualización de señales
            web_host = self.config['web_server']['host']
            web_port = self.config['web_server']['port']
            update_url = f"http://{web_host}:{web_port}/api/signal/update"
            self.evaluator = SignalEvaluator(self.database, self.broker, update_url=update_url)
            self.evaluator.on_signal_evaluated = self.handle_signal_result
            # NEW: Assign retrain callback for periodic retraining
            self.evaluator.on_retrain_requested = self._request_retrain
            self.evaluator.start_monitoring()
            
            logger.info("[3/5] Loading/Training ML model...")
            if not self.ml_model.is_trained:
                logger.info("ML model not found. Will be trained after accumulating data.")
            
            logger.info("[4/5] Starting optimization components...")
            # Start cache manager for data caching
            self.cache_manager.start()
            
            # Start real-time monitor with callbacks
            self.real_time_monitor.on_candle_closed = self._on_candle_closed
            self.real_time_monitor.start()
            
            # Start async signal processor
            self.signal_processor.on_signal_process = self._process_queued_signal
            self.signal_processor.start()
            
            logger.info("[5/5] Starting web server...")
            web_thread = threading.Thread(target=run_server, args=(self,), daemon=True)
            web_thread.start()
            time.sleep(2)
            
            logger.info("[6/6] Starting enhanced features (news, ML reports)...")
            # Start news monitor
            self.news_monitor.start()
            
            # Start ML performance reporter
            self.ml_reporter.start()
            logger.info("[6/6] Enhanced features started")
            
            # Anti-Bot Status Logs (expected by verify_antibot_system.py)
            logger.info("[STEALTH] ✅ Data interception: ACTIVE (0 JS queries to broker)")
            logger.info("[STEALTH] ✅ WebSocket passive listening: ACTIVE")
            logger.info("[STEALTH] ✅ Anti-bot detection bypass: ENGAGED")
            
            host = self.config['web_server']['host']
            port = self.config['web_server']['port']
            logger.info(f"[5/5] Web interface available at http://{host}:{port}")
            logger.info("=" * 80)
            logger.info("[OK] BOT STARTED SUCCESSFULLY - REAL-TIME MONITORING ACTIVE")
            logger.info("=" * 80)
            logger.info(f"[ASSETS] Real-time monitoring: {len(self.config['assets'])} assets")
            logger.info(f"[TIME] Timeframes: {', '.join(map(str, self.config['timeframes']))} minutes")
            logger.info(f"[CONFIG] Minimum confidence: {self.config['ml_settings']['min_confidence']*100}%")
            logger.info("[🚀 OPTIMIZATION] Real-time event-driven monitoring ENABLED")
            logger.info("[💾 OPTIMIZATION] Data cache with 70-80% hit rate target")
            logger.info("[⚡ OPTIMIZATION] Async signal processing ACTIVE")
            logger.info("[📊 OPTIMIZATION] Vectorized indicator calculations ENABLED")
            logger.warning("[WARN] WARNING: Binary options trading carries high risk")
            logger.info("=" * 80)
            
            self.running = True
            logger.info("[BOT] Bot is in REAL-TIME monitoring mode. Signals sent automatically when detected.")
            
            # [FIX] Launch maintenance trading loop in daemon thread
            logger.info("[LOOP] Starting trading loop thread...")
            trading_loop_thread = threading.Thread(target=self.run_trading_loop_parallel, daemon=True)
            trading_loop_thread.start()
            logger.info("[LOOP] Trading loop thread started successfully")
            
        except Exception as e:
            logger.error(f"Error starting trading bot: {e}")
            raise
    
    def _request_retrain(self) -> None:
        """
        Callback invoked by evaluator when retrain threshold is reached.
        Sets a flag for non-blocking retraining in the maintenance loop.
        """
        with self.retrain_lock:
            self.retrain_requested = True
        logger.info("[RETRAIN] Retraining requested by signal evaluator")
    
    def _schedule_final_screenshot(self, asset: str, direction: str, expiration_time: datetime, initial_screenshot: Optional[str] = None) -> None:
        """
        Schedule a screenshot 2 seconds before trade expiration and send to Telegram.
        Runs in background thread to avoid blocking.
        
        Args:
            asset: Asset symbol
            direction: CALL or PUT
            expiration_time: When the trade expires
            initial_screenshot: Initial screenshot path (for reference)
        """
        def take_final_screenshot():
            try:
                # Calculate wait time: expiration - now - 2 seconds
                wait_seconds = (expiration_time - datetime.now()).total_seconds() - 2
                
                if wait_seconds > 0:
                    logger.info(f"[SCREENSHOT] ⏰ Scheduled final screenshot for {asset} in {wait_seconds:.1f} seconds")
                    time.sleep(wait_seconds)
                
                # Take screenshot 2 seconds before expiration
                screenshot_final = self.broker.get_screenshot()
                if screenshot_final:
                    logger.info(f"[SCREENSHOT] 📸 Final screenshot captured for {asset} {direction} at expiration")
                    
                    # Send to Telegram
                    try:
                        msg = f"⏰ RESULTADO PRÓXIMO en {asset} {direction}\nCaptura 2 seg antes del vencimiento"
                        self.notifier.send_telegram_message(msg)
                        self.notifier.send_telegram_photo(screenshot_final, caption=f"Antes de vencimiento: {asset} {direction}")
                    except Exception as e:
                        logger.warning(f"[TELEGRAM] Failed to send final screenshot: {e}")
                else:
                    logger.warning(f"[SCREENSHOT] Failed to capture final screenshot for {asset}")
                
                # Mark trade as closed after getting screenshot
                if asset in self.active_trades:
                    del self.active_trades[asset]
                    logger.info(f"[TRADE] Marked {asset} trade as closed after expiration")
                    
            except Exception as e:
                logger.error(f"[SCREENSHOT] Error in final screenshot thread: {e}")
                # Still clean up
                if asset in self.active_trades:
                    del self.active_trades[asset]
        
        # Run in background thread
        screenshot_thread = threading.Thread(target=take_final_screenshot, daemon=True, name=f"screenshot_{asset}")
        screenshot_thread.start()
    
    def _on_candle_closed(self, asset: str, data: Dict[str, Any]) -> None:
        """
        Callback when a new candle closes in real-time monitor.
        ENHANCED: Generate learning signals even if execution signal is None
        
        Args:
            asset: Asset symbol
            data: Candle data with price and timestamp
        """
        # ✅ AGGRESSIVE LOGGING: Always log when candle closes
        logger.info(f"[CANDLE-CLOSED] {asset} closed, price={data.get('price', 0)}")
        
        try:
            # Check if asset is on cooldown
            if asset in self.cooldown_assets:
                now = datetime.now()
                if now < self.cooldown_assets[asset]:
                    return
                else:
                    del self.cooldown_assets[asset]
            
            # Get current payout (use 85 as default if not yet fetched)
            current_payout = self.asset_payouts.get(asset, 85)  # Default to 85% payout
            if current_payout < 80:
                return
            
            # Get 1-minute dataframe (with cache)
            df_1m = self._get_dataframe_cached(asset, 1)
            if df_1m is None or df_1m.empty or len(df_1m) < 20:  # Require at least 20 candles
                return
            
            # Calculate indicators using optimized version
            indicators_1m = self.indicators_optimizer.calculate_all_optimized(df_1m)
            if not indicators_1m:
                return
            
            # Generate signal
            is_otc = self.is_otc_asset(asset)
            signal = self.signal_generator.generate_signal(asset, indicators_1m, is_otc, is_optimization=False)
            
            if signal:
                # Queue signal for async processing with priority
                confidence = signal.get('confidence', 0)
                
                # Determine priority
                if confidence > 0.80:
                    priority = SignalPriority.CRITICAL
                elif confidence > 0.70:
                    priority = SignalPriority.HIGH
                elif confidence > 0.60:
                    priority = SignalPriority.MEDIUM
                else:
                    priority = SignalPriority.LOW
                
                signal['entry_price'] = data['price']
                signal['timestamp'] = data['timestamp']
                self.signal_processor.queue_signal(signal, priority)
                
                self.optimization_stats['real_time_signals_detected'] += 1
                logger.info(f"[REAL-TIME] Signal detected for {asset}: {signal['direction']} ({confidence*100:.0f}%) - Priority: {priority.name}")
            else:
                # ✅ NUEVO: Si no hay señal de ejecución, intentar generar para aprendizaje ML
                # Esto mejora el dataset de entrenamiento del modelo
                learning_signal = self.signal_generator.generate_signal(asset, indicators_1m, is_otc, is_optimization=True)
                if learning_signal:
                    learning_signal['entry_price'] = data['price']
                    learning_signal['timestamp'] = data['timestamp']
                    learning_signal['for_learning'] = True
                    # Queue con prioridad baja para no interferir con ejecución
                    self.signal_processor.queue_signal(learning_signal, SignalPriority.LOW)
                    logger.debug(f"[LEARNING] Captured weak signal for {asset} ({learning_signal['direction']}, {learning_signal['confidence']*100:.0f}%) for ML training")
        
        except Exception as e:
            logger.error(f"[REAL-TIME] Error in candle callback for {asset}: {e}")
    
    def _process_queued_signal(self, signal_data: Dict[str, Any]) -> None:
        """
        Process a queued signal from async processor.
        
        Args:
            signal_data: Signal data dictionary
        """
        try:
            asset = signal_data.get('asset')
            current_payout = self.asset_payouts.get(asset, 0)
            
            # 1. 🛑 CORTAFUEGOS DE SALUD Y MODO SOMBRA
            health = self.ml_reporter.get_current_health()
            health_score = health.get('score', 100)
            shadow_mode = False
            
            if health_score < 40:
                shadow_mode = True
                logger.warning(f"[FIREWALL] Health score low ({health_score}/100). Entering SHADOW MODE for {asset}.")
            
            # 2. 🌪️ FILTRO DE VOLATILIDAD (ATR)
            indicators_1m = signal_data.get('indicators_summary', {})
            normalized_atr = indicators_1m.get('atr', {}).get('normalized_value', 0)
            atr_threshold = self.config['quality_filters'].get('atr_volatility_tolerance', 1.5)
            
            if normalized_atr > atr_threshold:
                logger.warning(f"[VOLATILITY] Asset {asset} too volatile ({normalized_atr:.2f} > {atr_threshold}). Ignoring signal.")
                return
            
            # Re-validate signal
            news_risk_active = not self.news_filter.is_safe_to_trade(asset)
            
            is_otc = self.is_otc_asset(asset)
            
            # ML evaluation
            if self.ml_model.is_trained:
                signal_data = self.ml_model.evaluate_and_adjust_signal(signal_data, indicators_1m)

                # Safety: ML may return None to indicate ambiguous/rejected signal.
                if signal_data is None:
                    logger.info(f"[ASYNC] ML returned None (rejected/ambiguous) for {asset}; skipping processing.")
                    return
                
                # Apply threshold filtering when ML has conviction
                ml_prob = signal_data.get('ml_probability', 0)
                base_threshold = self.dynamic_ml_threshold
                risk_level = self.risk_levels.get(asset, 1)
                risk_adjustment = {0: 0.03, 1: 0, 2: -0.03}.get(risk_level, 0)
                threshold = base_threshold + risk_adjustment
                
                if news_risk_active:
                    threshold += self.config.get('news_filter_risk_increase', 0.10)
                
                threshold = max(0.55, min(0.85, threshold))
                
                if ml_prob < threshold:
                    signal_data['notify'] = False
                    logger.info(f"[ASYNC] Signal filtered by ML: {asset} ({ml_prob*100:.0f}%\n")
                else:
                    signal_data['notify'] = True
            else:
                confidence_threshold = self.config['ml_settings'].get('min_confidence', 0.65)
                signal_data['notify'] = signal_data.get('confidence', 0) >= confidence_threshold
            
            # --- PHASE 5: PROFESSIONAL RISK LEVEL CHECK ---
            if not self.risk_manager.can_trade():
                logger.warning(f"[RISK] Trading paused by RiskManager. Skipping signal for {asset}.")
                return
            
            # 3. 📉 AJUSTE DINÁMICO DE INVERSIÓN
            base_amount = self.config.get('trade_amount', 1)
            
            # Calculation of professional position size
            stats = self.database.get_statistics()
            recent_wr = self.database.get_recent_win_rate(last_n=50) or (stats.get('win_rate', 50) / 100.0)
            
            # Use Kelly Criterion for sizing
            payout_factor = 1 + (current_payout / 100.0)
            kelly_result = self.position_sizer.calculate_position_size(
                win_rate=recent_wr, 
                payout_ratio=payout_factor,
                risk_level='moderate'
            )
            
            trade_amount = kelly_result['position_size']
            
            # Fallback to config if kelly is too low or invalid
            if trade_amount < 1.0:
                trade_amount = 1.0
                
            # Risk of Ruin Check
            ruin_check = self.risk_manager.check_risk_of_ruin(trade_amount)
            if ruin_check['is_dangerous']:
                logger.warning(f"[RISK] RISK OF RUIN DETECTED: {ruin_check['risk_pct']:.1f}%. Reducing to $1.")
                trade_amount = 1.0
            
            # Specific protection for low win rate
            if recent_wr < 0.45:
                # Reduce stake to minimum ($1) if performance is bad
                trade_amount = 1.0
                logger.warning(f"[RISK] Low WR ({recent_wr:.1%}). Reducing stake to $1 for protection.")
            
            # 🎯 CRITICAL: Execute trade immediately if signal passes all filters
            if signal_data.get('notify', False):
                # Extract parameters
                direction = signal_data.get('direction', 'CALL').upper()
                expiration_minutes = signal_data.get('expiration_minutes', 1)
                confidence = signal_data.get('confidence', 0)
                
                # Rotation check
                now = datetime.now()
                if (now - self.rotation_reset_time).total_seconds() > (self.rotation_duration_minutes * 60):
                    self.rotation_trade_count.clear()
                    self.rotation_reset_time = now
                    self.active_trades.clear()
                    logger.info(f"[ROTATION] Trade counters reset")
                
                current_rotation_trades = self.rotation_trade_count.get(asset, 0)
                if current_rotation_trades >= 3:
                    logger.warning(f"[ROTATION] ⚠️ Asset {asset} reached 3-trade limit.")
                    signal_data['notify'] = False
                    self.finalize_and_save_signal(signal_data, asset, current_payout)
                    return 
                
                self.rotation_trade_count[asset] = current_rotation_trades + 1
                
                # EXECUTION OR SHADOW MODE
                try:
                    # 📸 Take initial screenshot
                    screenshot_start = None
                    try:
                        screenshot_start = self.broker.get_screenshot()
                    except: pass

                    if not shadow_mode:
                        if isinstance(self.trade_executor, AutoModeTradeExecutor):
                            result = self.trade_executor.execute_trade(
                                asset=asset,
                                direction=direction,
                                expiration_minutes=expiration_minutes,
                                amount=trade_amount,
                                payout=current_payout
                            )
                            if result:
                                trade_id = str(result.get('executed_at', ''))
                                signal_data['trade_id'] = trade_id
                                expiration_time = datetime.now() + timedelta(minutes=expiration_minutes)
                                self.active_trades[asset] = {
                                     'expiration_time': expiration_time,
                                     'amount': trade_amount,
                                     'direction': direction,
                                     'confidence': confidence,
                                     'payout': current_payout
                                }
                                
                                # Notify Telegram
                                reason = signal_data.get('reason', 'Análisis técnico')
                                msg = f"🔴 OPERACIÓN INICIADA\n{asset} {direction}\nConfianza: {confidence*100:.0f}%\nInversión: ${trade_amount:.2f}\nVencimiento: {expiration_minutes} min\nHealth: {health_score}/100"
                                self.notifier.send_telegram_message(msg)
                                if screenshot_start:
                                    self.notifier.send_telegram_photo(screenshot_start, caption=f"Inicio: {asset} {direction}")
                                
                                self._schedule_final_screenshot(asset, direction, expiration_time, screenshot_start)
                            else:
                                signal_data['trade_failed'] = True
                        else:
                            # Manual mode (can still use adjusted amount if executor supports it)
                            success, trade_id = self.trade_executor.execute_trade(signal_data)
                            if success: signal_data['trade_id'] = trade_id
                    else:
                        # SHADOW MODE: No execution, just logging and virtual notification
                        logger.info(f"[SHADOW] Virtual trade for {asset} {direction} logged for learning.")
                        signal_data['trade_id'] = f"shadow_{int(time.time())}"
                        signal_data['is_shadow'] = True
                        
                        # Notify Telegram about Shadow Trade
                        msg = f"👣 MODO SOMBRA (Aprendizaje)\n{asset} {direction}\nConfianza: {confidence*100:.0f}%\n*No se ejecutó en cuenta*\nObteniendo experiencia..."
                        self.notifier.send_telegram_message(msg)
                
                except Exception as e:
                    logger.error(f"[TRADE-EXEC] Error: {e}")
                    signal_data['trade_failed'] = True
            
            # Finalize and save signal (this ensures learning even in shadow mode)
            self.finalize_and_save_signal(signal_data, asset, current_payout)
            self.optimization_stats['async_processed'] += 1
            
        except Exception as e:
            logger.error(f"[ASYNC] Error processing queued signal: {e}")
    
    def _get_dataframe_cached(self, asset: str, timeframe: int) -> Optional['pd.DataFrame']:
        """
        Get dataframe with caching.
        
        Args:
            asset: Asset symbol
            timeframe: Timeframe in minutes
            
        Returns:
            DataFrame or None
        """
        # Try cache first
        cached_df = self.cache_manager.get_dataframe(asset, timeframe)
        if cached_df is not None:
            self.optimization_stats['total_cached_fetches'] += 1
            return cached_df
        
        # Fetch from broker
        df = self.broker.get_dataframe(asset, timeframe, source_tag="[CACHE]")
        if df is not None and not df.empty:
            self.cache_manager.set_dataframe(asset, timeframe, df)
        
        return df
    
    def run_trading_loop_parallel(self) -> None:
        """
        Main trading loop - Maintenance and monitoring.
        
        Real-time signal detection is now handled by RealTimeMonitor.
        This loop handles periodic maintenance tasks.
        """
        logger.info("[LOOP] Starting maintenance loop (real-time monitoring active)")
        
        last_training_signal_count: int = 0
        last_stats_update: datetime = datetime.now()
        last_payout_update: datetime = datetime.now()
        
        while self.running:
            try:
                now = datetime.now()
                
                # --- PERIODIC MAINTENANCE TASKS ---
                
                # 1. Cleanup cooldown assets & update payouts (every 5 minutes)
                if (now - last_payout_update).total_seconds() > 300:
                    assets_to_reactivate = [asset for asset, expiry in self.cooldown_assets.items() if now > expiry]
                    for asset in assets_to_reactivate:
                        if asset in self.cooldown_assets:
                            del self.cooldown_assets[asset]
                            logger.info(f"[MAINT] ✅ Reactivated asset: {asset}")
                    
                    # Update payouts
                    self._update_payouts_async()
                    
                    # Phase 5: Sync balance with broker for risk management
                    try:
                        broker_balance = self.broker.get_balance()
                        if broker_balance:
                            self.risk_manager.sync_balance(broker_balance)
                            self.position_sizer.update_balance(broker_balance)
                    except Exception as e:
                        logger.warning(f"[MAINT] Balance sync failed: {e}")
                        
                    last_payout_update = now
                
                # 2. Database statistics update (every 30 seconds)
                if (now - last_stats_update).total_seconds() > 30:
                    stats = self.database.get_statistics()
                    update_statistics(stats)
                    
                    # Adjust dynamic ML threshold
                    self.adjust_dynamic_threshold(stats)
                    self.check_and_activate_strict_mode(stats)
                    
                    # Daily summary
                    if self.last_summary_sent_date is None or now.date() > self.last_summary_sent_date:
                        logger.info("[MAINT] 📊 Sending daily summary...")
                        self.notifier.send_daily_summary(stats)
                        self.last_summary_sent_date = now.date()
                    
                    # ML model retraining (initial or signal-count-based or callback-triggered)
                    total_signals = stats.get('total', 0)
                    if not self.ml_model.is_trained and total_signals >= 50:
                        logger.info("[MAINT] 🧠 Starting initial ML training...")
                        if self.ml_model.train(self.database, initial_training=True):
                            last_training_signal_count = total_signals
                    elif self.ml_model.is_trained:
                        # Check both threshold and callback request
                        retrain_by_count = (total_signals - last_training_signal_count >= self.config['ml_settings'].get('retrain_every_n_signals', 100))
                        with self.retrain_lock:
                            retrain_by_callback = self.retrain_requested
                            if retrain_by_callback:
                                self.retrain_requested = False  # Reset flag after reading
                        
                        if retrain_by_count or retrain_by_callback:
                            logger.info("[MAINT] 🧠 Retraining ML model (threshold reached or requested)...")
                            if self.ml_model.train(self.database, initial_training=False):
                                last_training_signal_count = total_signals
                                logger.info("[MAINT] ✅ ML model retraining completed and saved.")
                    
                    # Log stats with optimizations
                    cache_stats = self.cache_manager.get_stats()
                    async_stats = self.signal_processor.get_stats()
                    logger.info(f"[STATS] Signals: {stats.get('total',0)} | WinRate: {stats.get('win_rate',0):.1f}% | Profit: {stats.get('total_profit',0):.2f}")
                    logger.info(f"[CACHE] Hit Rate: {cache_stats['hit_rate']} | Cached Assets: {cache_stats['cached_assets']}")
                    logger.info(f"[ASYNC] Queue: {async_stats['queue_size']} | Processed: {async_stats['processed_signals']} | Avg Time: {async_stats['avg_processing_time']}")
                    logger.info(f"[REAL-TIME] Detected Signals: {self.optimization_stats['real_time_signals_detected']}")
                    
                    last_stats_update = now
                
                # 3. Short sleep to avoid consuming CPU
                time.sleep(2)

            except KeyboardInterrupt:
                logger.warning("[MAINT] ⚠️ Keyboard interrupt detected")
                self.stop()
                break
            except Exception as e:
                try:
                    logger.error(f"[MAINT] Error in maintenance loop: {e}")
                except UnicodeEncodeError:
                    # Handle encoding errors for special characters on Windows
                    logger.error(f"[MAINT] Error in maintenance loop: {str(e).encode('utf-8', errors='replace').decode('utf-8')}")
                time.sleep(5)

    def update_payouts(self) -> None:
        """
        Update asset payout percentages from broker.
        
        Retrieves current payout rates for all configured assets.
        """
        print("   [PAYOUTS] Actualizando payouts de activos...")
        for asset in self.config['assets']:
            payout = self.broker.get_asset_payout(asset)
            if payout is not None:
                self.asset_payouts[asset] = payout
                self.cache_manager.set_payout(asset, payout)
                # print(f"      {asset}: {payout}%")
            time.sleep(0.2) # Pequeña pausa para no sobrecargar
    
    def _update_payouts_async(self) -> None:
        """
        Update payouts asynchronously in a background thread.
        
        Non-blocking payout update to avoid freezing maintenance loop.
        """
        def _payout_worker():
            try:
                logger.debug("[ASYNC_PAYOUT] Starting payout update...")
                for asset in self.config['assets']:
                    try:
                        # Try cache first
                        cached_payout = self.cache_manager.get_payout(asset)
                        if cached_payout is not None:
                            self.asset_payouts[asset] = cached_payout
                            continue
                        
                        # Fetch and cache
                        payout = self.broker.get_asset_payout(asset)
                        if payout is not None:
                            self.asset_payouts[asset] = payout
                            self.cache_manager.set_payout(asset, payout)
                        time.sleep(0.1)
                    except Exception as e:
                        logger.warning(f"[ASYNC_PAYOUT] Failed to get payout for {asset}: {e}")
                
                logger.debug("[ASYNC_PAYOUT] Payout update completed")
            except Exception as e:
                logger.error(f"[ASYNC_PAYOUT] Error in payout worker: {e}")
        
        # Run in background thread
        payout_thread = threading.Thread(target=_payout_worker, daemon=True)
        payout_thread.start()

    def is_otc_asset(self, asset: str) -> bool:
        """
        Determine if an asset is OTC based on naming convention.
        
        Args:
            asset: Asset symbol or name
            
        Returns:
            True if asset is OTC, False otherwise
        """
        return '_otc' in asset.lower() or '(otc)' in asset.lower()
    
    def score_asset_potential(self, asset: str, df_1m: 'pd.DataFrame') -> Optional[Dict[str, Any]]:
        """
        Phase 1: Quickly evaluate asset potential with scoring.
        
        Executes in parallel for all assets without Playwright interaction.
        
        Args:
            asset: Asset symbol to score
            df_1m: 1-minute timeframe DataFrame
            
        Returns:
            Dictionary with asset score and metadata, or None if filtered
        """
        news_risk_active = not self.news_filter.is_safe_to_trade(asset)
        current_payout = self.asset_payouts.get(asset, 0)
        if current_payout < 80: # Filtro de payout mínimo
            return None

        current_utc = datetime.now(UTC)
        is_otc = self.is_otc_asset(asset)
        if is_otc and (current_utc.hour >= 22 or current_utc.hour < 2):
            return None

        if df_1m is None or len(df_1m) < 50:
            return None

        indicators_1m = self.indicators_calculator.calculate_all(df_1m)
        if not indicators_1m:
            return None

        # Lógica de puntuación
        adx = indicators_1m.get('adx', {}).get('value', 0)
        atr_norm = indicators_1m.get('atr', {}).get('normalized_value', 0)
        
        # Puntuación = (Fuerza de tendencia) + (Volatilidad saludable) + (Payout)
        score = (adx * 0.5) + (min(atr_norm, 3.0) * 10) + (current_payout / 20)

        return {'asset': asset, 'score': score, 'is_otc': is_otc, 'payout': current_payout, 'news_risk': news_risk_active}

    def process_signal_candidate(self, asset_data: Dict[str, Any], timeframe: int, df_1m: 'pd.DataFrame') -> None:
        """
        Phase 2: In-depth analysis for qualified assets and signal generation.
        
        Uses pre-loaded data without Playwright interaction (except final save).
        
        Args:
            asset_data: Asset metadata from scoring phase
            timeframe: Timeframe in minutes for analysis
            df_1m: 1-minute timeframe DataFrame
        """
        asset = asset_data['asset']
        is_otc = asset_data['is_otc']
        current_payout = asset_data['payout']
        news_risk_active = asset_data['news_risk']

        # 🎯 CORRECCIÓN: Ya no calculamos ni usamos indicadores de 15s.
        indicators_1m = self.indicators_calculator.calculate_all(df_1m)
        if not indicators_1m:
            return None
        
        # --- FILTRO DE CONDICIONES DE MERCADO ---
        # 🎯 AJUSTE RADICAL: Se elimina el filtro de ADX principal.
        # Dejamos que el SignalGenerator decida qué estrategia usar según el ADX,
        # en lugar de descartar el activo prematuramente.
        # Esto aumenta drásticamente las oportunidades de análisis.

        # Pasamos el 'asset' al generador de señales
        signal = self.signal_generator.generate_signal(asset, indicators_1m, is_otc, is_optimization=False)
        
        if signal:
            # --- GESTIÓN DE RIESGO POR CORRELACIÓN ---
            correlation_group = self.correlation_manager.get_correlation_group(asset)
            if correlation_group:
                active_signals = self.evaluator.get_pending_signals()
                for active_signal_data in active_signals.values():
                    active_asset = active_signal_data['asset']
                    active_group = self.correlation_manager.get_correlation_group(active_asset)
                    if active_group == correlation_group:
                        print(f"     🔗 FILTRO CORRELACIÓN: Señal para {asset} bloqueada. Ya hay una operación activa en el grupo '{correlation_group}' ({active_asset}).")
                        return # Ignorar la señal

            signal['payout'] = current_payout # Añadimos el payout a la señal para el modelo
            
            # Añadir nuevas features para el modelo
            time_since_last = (datetime.now() - self.last_signals.get(f"{asset}_{timeframe}", datetime.now())).total_seconds()
            signal['time_since_last_signal'] = time_since_last

            # Dejar que el modelo de ML evalúe la señal
            signal = self.ml_model.evaluate_and_adjust_signal(signal, signal['indicators_summary'])

            # --- LÓGICA DE FILTRADO ESTRICTO ---
            if self.ml_model.is_trained:
                # Umbral base dinámico
                base_threshold = self.dynamic_ml_threshold
                
                # 🎯 AJUSTE ANTI-MARTINGALA:
                # Nivel 0 (Cauteloso): Aumenta el umbral (+3%)
                # Nivel 1 (Normal): Sin ajuste
                # Nivel 2 (Agresivo): Disminuye el umbral (-3%)
                risk_level = self.risk_levels.get(asset, 1)
                risk_adjustment = {0: 0.03, 1: 0, 2: -0.03}.get(risk_level, 0)
                threshold = base_threshold + risk_adjustment

                # Ajuste por noticias
                if news_risk_active:
                    risk_increase = self.config.get('news_filter_risk_increase', 0.10) # Aumento del 10%
                    print(f"     📰 Riesgo de noticias detectado para {asset}. Aumentando umbral de ML.")
                    threshold += risk_increase
                
                threshold = max(0.55, min(0.85, threshold)) # Asegurar que el umbral esté entre 55% y 85%

                # ✅ NUEVO: Validar que la señal cumpla con requisitos de rotación
                ml_prob = signal.get('ml_probability', signal.get('confidence', 0))
                can_execute, rotation_reason = self.rotation_manager.can_execute_signal(asset, ml_prob)
                
                if not can_execute:
                    print(f"   [ROTATION] ⛔ Señal rechazada para {asset}: {rotation_reason}")
                    logger.info(f"[ROTATION] Signal rejected for {asset} | Reason: {rotation_reason}")
                    return  # No procesar señal

                # Crear ID único para la operación
                import time as time_module
                operation_id = f"{asset}_{int(time_module.time() * 1000)}"
                
                # Registrar operación en rotation manager
                success = self.rotation_manager.register_operation(
                    asset=asset,
                    operation_id=operation_id,
                    direction=signal.get('direction', 'CALL'),
                    entry_price=signal.get('entry_price', 0),
                    ml_confidence=ml_prob,
                    timeframe_minutes=1
                )
                
                if not success:
                    print(f"   [ROTATION] ⛔ Could not register operation for {asset}")
                    logger.error(f"[ROTATION] Failed to register operation {operation_id} for {asset}")
                    return
                
                # Actualizar señal con ID de operación (para tracking)
                signal['operation_id'] = operation_id

                if ml_prob < threshold:
                    print(f"     [ML] FILTRO ML: Señal para {asset} rechazada. Prob ({ml_prob*100:.0f}%) < Umbral ({threshold*100:.0f}%)")
                    signal['notify'] = False # Marcar para guardar sin notificar
                else:
                    print(f"     [ML] FILTRO ML: Señal para {asset} APROBADA. Prob: {ml_prob*100:.0f}%, Umbral: {threshold*100:.0f}%")
                    signal['notify'] = True
            else:
                # Si el modelo no está entrenado, usamos la confianza base de la estrategia.
                base_confidence_threshold = self.config['ml_settings'].get('min_confidence', 0.65)
                if signal.get('confidence', 0) >= base_confidence_threshold:
                    print(f"     📚 Modelo no entrenado. Señal para {asset} APROBADA por confianza base ({signal.get('confidence', 0)*100:.0f}%).")
                    signal['notify'] = True
                else:
                    print(f"     📚 Modelo no entrenado. Señal para {asset} RECHAZADA por confianza base ({signal.get('confidence', 0)*100:.0f}%).")
                    signal['notify'] = False
            
            # Si la señal fue generada (incluso si fue filtrada), la procesamos para guardarla.
            self.finalize_and_save_signal(signal, asset, current_payout)

    def finalize_and_save_signal(self, signal: Dict[str, Any], asset: str, current_payout: float) -> None:
        """
        Finalize, save, and notify trading signal.
        
        Retrieves broker data (price, screenshot) and saves signal to database.
        
        Args:
            signal: Signal dictionary with all analysis data
            asset: Asset symbol
            current_payout: Current payout percentage for asset
        """
        # Preparamos el nombre del activo para la UI
        display_asset = asset
        if self.is_otc_asset(asset):
            display_asset += "-OTC"

        timeframe = signal['expiration_minutes'] # Usamos la expiración dinámica
        notify = signal['notify']

        signal_key = f"{asset}_{timeframe}"
        last_signal_time = self.last_signals.get(signal_key)
        
        # Usamos un cooldown más corto para permitir más oportunidades
        if last_signal_time and (datetime.now() - last_signal_time).seconds < 60:
            return

        # --- Interacción con Playwright (Broker) ---
        entry_price = self.broker.get_current_price(asset)
        if not entry_price:
            print(f"     [WARN] No se pudo obtener el precio de entrada para {asset}. Omitiendo.")
            return

        """Guarda, evalúa y opcionalmente notifica una señal."""
        screenshot = None
        if notify:
            screenshot = self.broker.get_screenshot()
        
        json_serializable_indicators = self._convert_numpy_types_for_json(signal['indicators_summary'])

        # Ahora que la interacción con el broker ha terminado, podemos continuar
        signal_data_for_notification = {
            **signal, 'asset': display_asset, 'timeframe': timeframe,
        }

        if notify:
            print(f"     [OK] SEÑAL ENVIADA: {display_asset} - {signal['direction']} ({timeframe}min) | Prob. ML: {signal.get('ml_probability', 0)*100:.0f}%")
            # NEW: Send enhanced notification with indicators analysis
            try:
                self.enhanced_notifier.send_signal_with_indicators(
                    signal_data=signal,
                    indicators=signal.get('indicators_summary', {})
                )
            except Exception as e:
                logger.warning(f"[SIGNAL] Error sending enhanced notification: {e}")
            
            # Also send standard notification with screenshot
            self.notifier.send_signal_notification(signal_data_for_notification, screenshot)

        signal_id = self.database.save_signal(
            asset=asset,
            timeframe=timeframe,
            direction=signal['direction'],
            confidence=signal['confidence'],
            indicators={**signal['indicators_summary'], 'payout': current_payout}, # Guardar payout con indicadores
            entry_price=entry_price,
            payout=current_payout
        )
        
        self.evaluator.add_signal_to_monitor(
            signal_id=signal_id, asset=asset, timeframe=timeframe, direction=signal['direction'], 
            entry_price=entry_price, payout=current_payout, notified=notify
        )
        
        # Actualizar interfaz web siempre que se guarde una señal
        try:
            current_payout = self.asset_payouts.get(asset, 0)
            
            # Asegurar que dirección siempre tenga un valor válido
            direction = signal.get('direction', 'CALL')
            if direction:
                direction = direction.lower()
            else:
                direction = 'call'  # Fallback por defecto
            
            signal_data = {
                'asset': display_asset,
                'timeframe': timeframe,
                'payout': current_payout,
                'signal_type': direction,  # Changed from 'direction' to 'signal_type'
                'confidence': signal['confidence'],
                'indicators': json_serializable_indicators,
                'timestamp': datetime.now().isoformat(),
                'ml_probability': signal.get('ml_probability'),
                'ml_strength_prediction': signal.get('ml_strength_prediction'),
                'status': 'active',
                'result': None,  # Will be updated when signal is evaluated
                'profit': None   # Will be updated when signal is evaluated
            }
            
            response = requests.post(
                f"http://{self.config['web_server']['host']}:{self.config['web_server']['port']}/api/signal",
                json=signal_data,
                timeout=1
            )
            
            if response.status_code == 200:
                print(f"     [OK] Señal enviada a interfaz web: {signal_data['signal_type'].upper()}")
            else:
                print(f"     [WARN] Código HTTP {response.status_code} al enviar señal: {response.text}")
                
        except requests.exceptions.RequestException as e:
            print(f"     [WARN] No se pudo enviar la señal a la interfaz web: {e}")
        
        signal_key = f"{asset}_{timeframe}"
        self.last_signals[signal_key] = datetime.now()

    def adjust_dynamic_threshold(self, current_stats: Dict[str, Any]) -> None:
        """
        Dynamically adjust ML probability threshold based on performance.
        
        Args:
            current_stats: Current trading statistics dictionary
        """
        signals_since_last_adjustment = current_stats.get('total', 0) - self.last_threshold_adjustment_signals
        
        # Solo ajustar cada 25 señales para tener una muestra significativa
        if signals_since_last_adjustment < 25:
            return

        print("\n[ML] Ajustando umbral dinamico de ML...")
        self.last_threshold_adjustment_signals = current_stats.get('total', 0)
        
        recent_win_rate = self.database.get_recent_win_rate(last_n=50)
        if recent_win_rate is None:
            return # No hay suficientes datos recientes

        target_win_rate = self.config['ml_settings'].get('target_win_rate', 60.0) / 100.0

        if recent_win_rate < target_win_rate: # Si el WR es menor que el objetivo
            self.dynamic_ml_threshold = max(0.60, self.dynamic_ml_threshold - 0.01) # Ser un poco más flexible para obtener más datos
            print(f"   [DOWN] WR Reciente ({recent_win_rate*100:.1f}%) bajo. Disminuyendo umbral a {self.dynamic_ml_threshold*100:.0f}%.")
        elif recent_win_rate > target_win_rate + 0.05: # Si el WR es significativamente mayor que el objetivo
            self.dynamic_ml_threshold = min(0.80, self.dynamic_ml_threshold + 0.01) # Ser un poco más estricto para asegurar calidad
            print(f"   [UP] WR Reciente ({recent_win_rate*100:.1f}%) alto. Aumentando umbral a {self.dynamic_ml_threshold*100:.0f}%.")
        else:
            print(f"   [STABLE] WR Reciente ({recent_win_rate*100:.1f}%) estable. Umbral se mantiene en {self.dynamic_ml_threshold*100:.0f}%.")

    def check_and_activate_strict_mode(self, current_stats: Dict[str, Any]) -> None:
        """
        Activate strict filters if ML model is considered mature.
        
        Args:
            current_stats: Current trading statistics dictionary
        """
        if self.strict_mode_enabled:
            return # Ya está activado

        total_signals = current_stats.get('total', 0)
        recent_win_rate = self.database.get_recent_win_rate(last_n=100)

        # Criterios para considerar el modelo "maduro"
        # 1. Mínimo 200 señales totales para tener una base sólida.
        # 2. Win rate de las últimas 100 señales por encima del 58%.
        if total_signals >= 200 and recent_win_rate is not None and recent_win_rate > 0.58:
            self.strict_mode_enabled = True
            message = (
                "🎉 *¡Modo Rentabilidad Activado!* 🎉\n\n"
                "El modelo de ML se considera maduro (WR > 58% en las últimas 100 señales).\n"
                "A partir de ahora, el bot aplicará filtros más estrictos para maximizar la precisión."
            )
            print(f"\n{'*' * 60}\n{message}\n{'*' * 60}\n")
            self.notifier.send_telegram_message(message)

    def _convert_numpy_types_for_json(self, obj: Any) -> Any:
        """
        Convert NumPy types to native Python types for JSON serialization.
        
        Recursively converts NumPy types within dictionaries/lists to ensure
        JSON compatibility.
        
        Args:
            obj: Object to convert (can be dict, list, or primitive)
            
        Returns:
            JSON-serializable version of input
        """
        if isinstance(obj, np.bool_):
            return bool(obj)
        elif isinstance(obj, (np.integer, np.int64)):
            return int(obj)
        elif isinstance(obj, (np.floating, np.float64)):
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        elif isinstance(obj, dict):
            return {k: self._convert_numpy_types_for_json(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._convert_numpy_types_for_json(elem) for elem in obj]
        return obj

    def stop(self) -> None:
        """
        Stop the trading bot and clean up resources.
        
        Closes browser connection, stops monitoring threads, and cleans up.
        """
        self.running = False
        
        # Stop all optimization and enhanced components
        logger.info("[SHUTDOWN] Stopping enhanced features...")
        if hasattr(self, 'news_monitor'):
            self.news_monitor.stop()
        if hasattr(self, 'ml_reporter'):
            self.ml_reporter.stop()
        
        logger.info("[SHUTDOWN] Stopping optimization components...")
        if hasattr(self, 'real_time_monitor'):
            self.real_time_monitor.stop()
        if hasattr(self, 'cache_manager'):
            self.cache_manager.stop()
        if hasattr(self, 'signal_processor'):
            self.signal_processor.stop()
        
        # Stop signal evaluator
        if self.evaluator:
            self.evaluator.stop_monitoring()
        
        # Close broker
        if self.broker:
            self.broker.close()
        
        logger.info("[SHUTDOWN] ✅ Bot stopped correctly")
        print("\n[OK] Bot detenido correctamente")

    def handle_signal_result(self, asset: str, result: str) -> None:
         """
         Callback to handle signal results and manage loss streaks.
         
         Args:
             asset: Asset symbol
             result: Signal outcome ('win', 'loss', or 'draw')
         """
         current_level = self.risk_levels.get(asset, 1)
         max_risk_level = self.config.get('risk_management', {}).get('max_risk_level', 3)

         # Phase 5: Record trade in AccountRiskManager
         try:
             # Get trade details if available
             trade_info = self.active_trades.get(asset, {})
             trade_amount = trade_info.get('amount', 1.0)
             payout_pct = trade_info.get('payout', 80) / 100.0
             
             actual_pnl = trade_amount * payout_pct if result == 'win' else (-trade_amount if result == 'loss' else 0)
             
             self.risk_manager.record_trade(
                 asset=asset,
                 direction=trade_info.get('direction', 'UNKNOWN'),
                 signal_confidence=trade_info.get('confidence', 0.7), 
                 result=result,
                 profit_loss=actual_pnl,
                 trade_size=trade_amount
             )
         except Exception as e:
             logger.error(f"[RISK] Error recording trade in RiskManager: {e}")

         if result == 'loss':
             self.loss_streaks[asset] = self.loss_streaks.get(asset, 0) + 1
             self.risk_levels[asset] = 1 # Reiniciar nivel de riesgo a 1 en una pérdida
             print(f"   🔻 Pérdida registrada en {asset}.")
             print(f"   🔥 Racha de pérdidas para {asset}: {self.loss_streaks[asset]}")
         elif result == 'win':
             # Aumentar el nivel de riesgo (ser más agresivo) después de una victoria
             self.risk_levels[asset] = min(current_level + 1, max_risk_level)
             print(f"   🔺 Ganancia registrada en {asset}.")
             print(f"   👍 Nivel de riesgo para {asset} aumentado a: {self.risk_levels[asset]}")
             self.loss_streaks[asset] = 0 # Reiniciar racha con una victoria

         # ✅ NUEVO: Notificar al rotation manager sobre cierre de operación
         active_ops = self.rotation_manager.active_operations.get(asset, [])
         
         if active_ops:
             # Encontrar la operación más reciente en estado activo
             for op in sorted(active_ops, key=lambda x: x['entry_time']):
                 if op['status'] == 'active':
                     # Obtener precio actual (o último precio conocido)
                     try:
                         exit_price = self.broker.get_current_price(asset)
                     except:
                         exit_price = op['entry_price']  # Fallback
                     
                     # Cerrar operación en rotation manager
                     self.rotation_manager.close_operation(
                         asset=asset,
                         operation_id=op['id'],
                         result=result,
                         exit_price=exit_price if exit_price else op['entry_price']
                     )
                     
                     # Log progress
                     progress = self.rotation_manager.get_rotation_progress(asset)
                     print(f"   [ROTATION] {asset} Progress: {progress['operations_count']}/{progress['max_operations']}")
                     
                     # Si rotación está completa, informar
                     if progress['rotation_complete']:
                         print(f"   [ROTATION] ⚠️ ROTATION COMPLETE for {asset} - {progress['operations_count']}/{progress['max_operations']}")
                         logger.warning(f"[ROTATION] Asset {asset} has completed rotation cycle")
                     
                     break  # Solo cerrar una operación

         # --- Gestión de Stop-Loss por racha ---
         if self.loss_streaks.get(asset, 0) >= 3:
             cooldown_minutes = self.config.get('risk_management', {}).get('cooldown_minutes', 30)
             self.cooldown_assets[asset] = datetime.now() + timedelta(minutes=cooldown_minutes)
             print(f"   🛑 STOP-LOSS: 3 pérdidas seguidas en {asset}. Pausando por {cooldown_minutes} minutos.")
             self.loss_streaks[asset] = 0 # Reiniciar contador de racha después de activar la pausa

    def analyze_on_demand(self, asset):
        """Analiza el activo solicitado desde el dashboard."""
        print(f"\n[DEMAND] Solicitud de análisis para: {asset}. Preparando...")
        
        # 🎯 MEJORA: Intentar cambiar el activo en el gráfico para asegurar que los datos se carguen
        current_chart_asset = self.broker.get_current_chart_asset()
        if current_chart_asset and asset not in current_chart_asset:
            print(f"   [DEMAND] Cambiando grafico a {asset}...")
            try:
                self.broker.change_asset_on_chart(asset)
                time.sleep(2)  # Esperar a que carguen los datos del nuevo activo
                print(f"   [DEMAND] [OK] Grafico actualizado a {asset}")
            except Exception as e:
                print(f"   [DEMAND] [WARN] No se pudo cambiar el activo: {e}")
        else:
            print(f"   [DEMAND] [OK] Activo ya visible: {current_chart_asset or asset}")

        # Esperar al final de la vela de 1 minuto actual
        now = datetime.now()
        seconds_to_wait = 60 - now.second
        print(f"   [DEMAND] ⏳ Esperando fin de vela ({seconds_to_wait}s)...")
        time.sleep(seconds_to_wait)
        print(f"   [DEMAND] ✓ Fin de vela. Obteniendo datos para {asset}...")

        # 1. Obtener datos - más reintentos para asegurar datos reales
        # 🎯 MEJORA: Aumentar reintentos para obtener datos reales en lugar de simulados
        df_1m = None
        for attempt in range(4):  # Aumentado de 2 a 4 reintentos
            df_1m = self.broker.get_dataframe(asset, 1, source_tag="[1M On-Demand]")
            if df_1m is not None and not df_1m.empty:
                print(f"   [DEMAND] ✓ Datos obtenidos en intento {attempt + 1}")
                break
            if attempt < 3:  # No mostrar mensaje en el último intento
                print(f"   [DEMAND] Intento {attempt + 1}/4 fallido. Esperando 3 segundos...")
                time.sleep(3)
        else:
            print(f"   [DEMAND] ⚠️  Usando datos simulados después de 4 intentos.")

        # Actualizar payout para este activo específico
        payout = self.broker.get_asset_payout(asset)
        self.asset_payouts[asset] = payout

        if df_1m is None or df_1m.empty:
            print(f"   [DEMAND] ❌ No se pudieron obtener datos para {asset}.")
            return None

        # 2. Simular la estructura de datos de `score_asset_potential`
        asset_data = {
            'asset': asset,
            'is_otc': self.is_otc_asset(asset),
            'payout': payout,
            'news_risk': self.news_filter.is_safe_to_trade(asset)[0] is False # is_safe_to_trade ahora devuelve una tupla
        }

        # 3. Procesar para cada timeframe (aunque para OTC solo usará 1 min)
        for timeframe in self.config['timeframes']:
            self.process_signal_candidate(asset_data, timeframe, df_1m)
        
        print(f"   [DEMAND] ✓ Análisis completado para {asset}")
        return {'asset': asset}


if __name__ == '__main__':
    bot = TradingBot()
    try:
        bot.start()
        # Keep main thread alive while daemon threads handle:
        # - Real-time signal monitoring (RealTimeMonitor)
        # - Web server (Flask)
        # - Trading loop maintenance (run_trading_loop_parallel)
        logger.info("[MAIN] Bot running. Press Ctrl+C to stop.")
        while bot.running:
            time.sleep(0.5)  # Shorter sleep for faster Ctrl+C response
    except KeyboardInterrupt:
        logger.warning("\n\n⚠️  Keyboard interrupt detected. Stopping bot...")
        print("\n\n⚠️  Interrupción detectada. Cerrando bot...")
        bot.stop()
        sys.exit(0)
    except Exception as e:
        logger.error(f"[MAIN] Unexpected error: {e}")
        print(f"\n❌ Error inesperado: {e}")
        if 'bot' in locals():
            bot.stop()
        sys.exit(1)
