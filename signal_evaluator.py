"""
Signal Evaluator Module - Phase 3 Type Hints Implementation

Evaluates trading signals at expiration, calculating outcomes and profits.
Thread-safe monitoring of pending signals with callback notifications.
"""

import time
from datetime import datetime, timedelta
import threading
from typing import Dict, Any, Optional, Callable
import requests

class SignalEvaluator:
    EPSILON: float = 1e-05
    GRACE_SECONDS: float = 0.5
    """
    Monitors and evaluates trading signals at expiration times.
    
    Attributes:
        database: Database connection for storing results
        broker_capture: Broker connection for price data
        pending_signals: Dictionary of signals awaiting evaluation
        evaluation_thread: Background thread for signal monitoring
        running: Flag for thread control
        lock: Thread lock for safe dictionary access
        on_signal_evaluated: Callback function for signal results
    """
    
    def __init__(self, database: Any, broker_capture: Any, notifier: Any = None, update_url: str = "http://127.0.0.1:5000/api/signal/update") -> None:
        """
        Initialize signal evaluator.
        
        Args:
            database: Database instance for storing signal results
            broker_capture: BrokerCapture instance for price data
            notifier: Notifier instance for Telegram notifications (optional)
            update_url: URL endpoint for posting signal updates to web interface
        """
        import os
        import json
        self.database = database
        self.broker_capture = broker_capture
        self.notifier = notifier
        self.pending_signals: Dict[str, Dict[str, Any]] = {}
        self.evaluation_thread: Optional[threading.Thread] = None
        self.running: bool = False
        self.update_url = update_url
        self.lock: threading.Lock = threading.Lock()
        self.on_signal_evaluated: Optional[Callable[[str, str], None]] = None
        self.price_tolerance: float = 0.00005

        # Persistence for ML training dataset
        self.data_dir = os.path.join(os.path.abspath('.'), 'data')
        try:
            os.makedirs(self.data_dir, exist_ok=True)
        except Exception:
            pass
        self.training_csv_path = os.path.join(self.data_dir, 'ml_training_signals.csv')
        self.retrain_counter = 0
        self.retrain_threshold = 500  # default: retrain every 500 new labeled signals
        self.on_retrain_requested: Optional[Callable[[], None]] = None
        self._json = json
    
    def start_monitoring(self) -> None:
        """
        Start background signal evaluation thread.
        """
        self.running = True
        self.evaluation_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.evaluation_thread.start()
        print("Monitor de evaluación iniciado")
    
    def stop_monitoring(self) -> None:
        """
        Stop background signal evaluation thread.
        """
        self.running = False
        if self.evaluation_thread:
            self.evaluation_thread.join()
    
    def add_signal_to_monitor(self, signal_id: str, asset: str, timeframe: int, 
                             direction: str, entry_price: float, payout: float, notified: bool) -> None:
        """
        Add signal to monitoring queue.
        
        Args:
            signal_id: Unique signal identifier
            asset: Asset name (e.g., 'EURUSD')
            timeframe: Signal expiration in minutes
            direction: 'CALL' or 'PUT'
            entry_price: Entry price at signal generation
            payout: Payout percentage on win
            notified: Whether a notification was sent for this signal
        """
        expiration_time = datetime.now() + timedelta(minutes=timeframe)
        
        with self.lock: # Protegemos la escritura
            self.pending_signals[signal_id] = {
                'asset': asset,
                'timeframe': timeframe,
                'payout': payout, # Guardamos el payout
                'direction': direction,
                'entry_price': entry_price,
                'expiration_time': expiration_time,
                'notified': notified
            }
        
        print(f"Señal {signal_id} agregada al monitor. Expira a las {expiration_time.strftime('%H:%M:%S')}")

    def get_pending_signals(self) -> Dict[str, Dict[str, Any]]:
        """
        Get safe copy of pending signals dictionary.
        
        Returns:
            Dictionary of pending signals with IDs as keys
        """
        with self.lock:
            return self.pending_signals.copy()
    
    def _monitor_loop(self) -> None:
        """
        Background monitoring loop that evaluates expired signals.
        CRITICAL FIX: Remove signals from pending after evaluation
        """
        from logger_config import setup_logger
        logger_monitor = setup_logger(__name__)
        
        while self.running:
            current_time = datetime.now()
            
            with self.lock:
                signals_to_evaluate = {
                    sid: sdata for sid, sdata in self.pending_signals.items() 
                    if current_time >= sdata['expiration_time']
                }
            
            for signal_id, signal_data in signals_to_evaluate.items():
                # Ventana de gracia para consolidación de close
                time.sleep(self.GRACE_SECONDS)
                try:
                    self._evaluate_signal(signal_id, signal_data)
                    
                    # ✅ CRITICAL FIX: Ensure signal is removed from pending
                    with self.lock:
                        if signal_id in self.pending_signals:
                            del self.pending_signals[signal_id]
                            logger_monitor.info(f"[EVALUATOR] Signal {signal_id} removed from pending after evaluation")
                except Exception as e:
                    logger_monitor.error(f"[EVALUATOR] Error evaluating signal {signal_id}: {e}", exc_info=True)
                    # Still try to remove it from pending to avoid infinite loop
                    with self.lock:
                        if signal_id in self.pending_signals:
                            del self.pending_signals[signal_id]
            
            # Log pending signals count
            with self.lock:
                pending_count = len(self.pending_signals)
            if pending_count > 0:
                logger_monitor.debug(f"[EVALUATOR] Pending signals: {pending_count}")
            
            time.sleep(1)
    
    def _evaluate_signal(self, signal_id: str, signal_data: Dict[str, Any]) -> None:
        """
        Evaluate signal at expiration and store result.
        
        Args:
            signal_id: Unique signal identifier
            signal_data: Signal data dictionary with asset, direction, prices
        """
        try:
            # Intentar obtener cierre de la vela de expiración desde WS
            exit_price = None
            try:
                exit_price = self.broker_capture.get_close_at_expiration(
                    signal_data['asset'], signal_data['expiration_time'], signal_data['timeframe']
                )
            except Exception:
                exit_price = None
            
            # Fallback al precio actual si no hay vela
            if exit_price is None:
                exit_price = self.broker_capture.get_current_price(signal_data['asset'])
                if exit_price is None:
                    return
            
            entry_price = signal_data['entry_price']
            direction = signal_data['direction']
            payout_percentage = signal_data.get('payout', 85) / 100.0
            
            # Regla determinística con draws cuando el movimiento es negligible
            price_movement = abs(exit_price - entry_price)
            if price_movement < self.EPSILON:
                result = 'draw'
                profit = 0.0
                outcome = 0
            elif direction == 'CALL':
                if exit_price > entry_price:
                    result = 'win'
                    outcome = 1
                    profit = payout_percentage
                else:
                    result = 'loss'
                    profit = -1.0
                    outcome = 0
            elif direction == 'PUT':
                if exit_price < entry_price:
                    result = 'win'
                    outcome = 1
                    profit = payout_percentage
                else:
                    result = 'loss'
                    profit = -1.0
                    outcome = 0
            else:
                result = 'loss'
                profit = -1.0
                outcome = 0
            
            movement_strength = 0
            if result == 'win':
                if direction == 'CALL':
                    if exit_price >= entry_price * 1.0015: movement_strength = 2 # Fuerte
                    elif exit_price > entry_price: movement_strength = 1 # Moderado
                elif direction == 'PUT':
                    if exit_price <= entry_price * 0.9985: movement_strength = 2 # Fuerte
                    elif exit_price < entry_price: movement_strength = 1 # Moderado

            self.database.update_signal_result(
                signal_id, result, profit, exit_price, movement_strength, outcome
            )
            
            # 🎯 NEW PHASE 5: Send trade result notification to Telegram
            try:
                if self.notifier:
                    self.notifier.send_trade_result({
                        'asset': signal_data['asset'],
                        'result': result.upper(),
                        'profit': profit,
                        'entry_price': entry_price,
                        'exit_price': exit_price
                    })
                    print(f"   [OK] Resultado enviado a Telegram: {signal_data['asset']} {result.upper()}")
                else:
                    print(f"   [WARN] Notifier no disponible para {signal_data['asset']}")
            except Exception as notify_e:
                print(f"   [ERROR] Error enviando resultado a Telegram para la señal {signal_id}: {notify_e}")
            
            # 🎯 FIX: Actualizar la tabla de datos de ML de forma segura
            try:
                self.database.update_ml_training_data(
                    signal_id=signal_id,
                    exit_price=exit_price,
                    exit_time=datetime.now(),
                    result=result,
                    won=outcome
                )
            except Exception as ml_e:
                print(f"   ⚠️  Error al actualizar la tabla ML para la señal {signal_id}: {ml_e}")

            # Persistir señal etiquetada para reentrenamiento (CSV + JSON de indicadores)
            try:
                indicators = signal_data.get('indicators_summary') or signal_data.get('indicators') or {}
                row = {
                    'signal_id': signal_id,
                    'asset': signal_data.get('asset'),
                    'timeframe': signal_data.get('timeframe'),
                    'direction': signal_data.get('direction'),
                    'entry_price': entry_price,
                    'exit_price': exit_price,
                    'result': result,
                    'won': int(outcome),
                    'profit': profit,
                    'payout': signal_data.get('payout', None),
                    'exit_time': datetime.now().isoformat(),
                    'ml_probability': signal_data.get('ml_probability', None),
                    'confidence': signal_data.get('confidence', None),
                    'notified': bool(signal_data.get('notified', False)),
                    'indicators_json': self._json.dumps(indicators)
                }

                # Append as CSV line with header creation if needed
                import csv
                header = list(row.keys())
                file_exists = False
                try:
                    file_exists = __import__('os').path.exists(self.training_csv_path)
                except Exception:
                    file_exists = False

                with open(self.training_csv_path, 'a', newline='', encoding='utf-8') as csvfile:
                    writer = csv.DictWriter(csvfile, fieldnames=header)
                    if not file_exists:
                        writer.writeheader()
                    writer.writerow(row)

                # Increment counter and maybe request retrain
                with self.lock:
                    self.retrain_counter += 1
                    if self.retrain_counter >= self.retrain_threshold:
                        self.retrain_counter = 0
                        # Trigger retrain callback if present
                        try:
                            if self.on_retrain_requested:
                                print("[EVALUATOR] Retrain threshold reached - requesting retrain job")
                                self.on_retrain_requested()
                        except Exception as cb_e:
                            print(f"[EVALUATOR] Error invoking retrain callback: {cb_e}")

            except Exception as persist_e:
                print(f"   ⚠️  Error al persistir la señal para ML {signal_id}: {persist_e}")

            # Notificar al bot principal sobre el resultado
            if self.on_signal_evaluated:
                self.on_signal_evaluated(signal_data['asset'], result)
            
            
            
            # Actualizar la interfaz web con el resultado de la evaluación
            try:
                update_payload = {
                    'signal_id': signal_id, # 🎯 FIX: Incluir el ID de la señal para que el dashboard sepa cuál actualizar
                    'asset': signal_data['asset'],
                    'timeframe': signal_data['timeframe'],
                    'result': result,
                    'profit': profit,
                    'status': 'evaluated'
                }
                requests.post(
                    self.update_url,
                    json=update_payload,
                    timeout=1
                )
            except Exception as e:
                print(f"   ⚠️  No se pudo actualizar la señal en el dashboard: {e}")
            
            # ✅ NOTE: Signal removal now handled in _monitor_loop to avoid duplicate deletions
            # This method just updates the database and notifies
            
            print(f"Señal {signal_id} evaluada: {result.upper()} | Entry: {entry_price:.5f} | Exit: {exit_price:.5f} | Profit: {profit}")
            
        except Exception as e:
            print(f"Error evaluando señal {signal_id}: {e}")
