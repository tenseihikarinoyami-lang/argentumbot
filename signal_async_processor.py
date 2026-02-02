"""
Async Signal Processor - Non-Blocking Signal Processing

Processes signals asynchronously to avoid blocking the main monitoring loop.
Provides priority queue and batch processing capabilities.
"""

import threading
import time
from datetime import datetime
from typing import Dict, Any, Optional, Callable, List
import queue
from enum import Enum
from logger_config import setup_logger

logger = setup_logger(__name__)


class SignalPriority(Enum):
    """Signal priority levels."""
    CRITICAL = 1  # High confidence signals
    HIGH = 2      # Good signals
    MEDIUM = 3    # Acceptable signals
    LOW = 4       # Speculative signals


class SignalAsyncProcessor:
    """
    Asynchronous signal processor with priority queue.
    
    Features:
    - Non-blocking signal processing
    - Priority-based queue
    - Batch processing
    - Automatic retry on failures
    - Performance tracking
    - 🎯 ANTI-DUPLICATE: Prevents duplicate signals for same asset
    """
    
    def __init__(self, max_queue_size: int = 1000) -> None:
        """
        Initialize async processor.
        
        Args:
            max_queue_size: Maximum signals in queue
        """
        self.max_queue_size = max_queue_size
        self.signal_queue: queue.PriorityQueue = queue.PriorityQueue(maxsize=max_queue_size)
        self.processing_thread: Optional[threading.Thread] = None
        self.running: bool = False
        self.lock: threading.Lock = threading.Lock()
        
        # Callbacks
        self.on_signal_process: Optional[Callable[[Dict[str, Any]], None]] = None
        
        # Statistics
        self.processed_count = 0
        self.failed_count = 0
        self.total_processing_time = 0
        
        # 🎯 ANTI-DUPLICATE: Track queued signals per asset
        self.queued_assets: Dict[str, Dict[str, Any]] = {}  # asset -> signal being processed
        self.processing_lock: threading.Lock = threading.Lock()
    
    def start(self) -> None:
        """Start async processing thread."""
        if self.running:
            return
        
        self.running = True
        self.processing_thread = threading.Thread(target=self._process_loop, daemon=True)
        self.processing_thread.start()
        logger.info("[ASYNC] ✅ Async signal processor started")
    
    def stop(self) -> None:
        """Stop processing thread."""
        self.running = False
        if self.processing_thread:
            self.processing_thread.join(timeout=5)
        logger.info("[ASYNC] ⛔ Async signal processor stopped")
    
    def queue_signal(self, signal_data: Dict[str, Any], 
                    priority: SignalPriority = SignalPriority.MEDIUM) -> bool:
        """
        Queue a signal for processing.
        
        🎯 ANTI-DUPLICATE: Only queue if no signal for this asset is already queued.
        
        Args:
            signal_data: Signal data dictionary
            priority: Priority level
            
        Returns:
            True if queued successfully, False if queue full or duplicate
        """
        asset = signal_data.get('asset')
        
        # 🎯 ANTI-DUPLICATE: Check if signal already queued for this asset
        with self.processing_lock:
            if asset in self.queued_assets:
                logger.warning(f"[ASYNC] ⚠️ DUPLICATE REJECTED: {asset} already has a queued signal. Ignoring this one.")
                self.failed_count += 1
                return False
            
            # Mark this asset as having a queued signal
            self.queued_assets[asset] = signal_data
        
        try:
            # Create priority entry
            priority_entry = (
                priority.value,  # Lower value = higher priority
                datetime.now().isoformat(),  # Timestamp for FIFO within same priority
                signal_data
            )
            
            self.signal_queue.put_nowait(priority_entry)
            logger.debug(f"[ASYNC] Signal queued: {asset} - Priority: {priority.name}")
            return True
            
        except queue.Full:
            logger.warning(f"[ASYNC] Queue full, rejecting signal for {asset}")
            # Remove from queued_assets since we failed to queue
            with self.processing_lock:
                if asset in self.queued_assets:
                    del self.queued_assets[asset]
            self.failed_count += 1
            return False
    
    def _process_loop(self) -> None:
        """
        Main processing loop - continuously processes queued signals.
        """
        batch_size = 5
        batch_timeout = 0.5  # seconds
        batch = []
        last_batch_time = time.time()
        
        while self.running:
            try:
                current_time = time.time()
                timeout = batch_timeout - (current_time - last_batch_time)
                
                if timeout < 0:
                    timeout = 0.1
                
                try:
                    # Try to get a signal with timeout
                    _, _, signal_data = self.signal_queue.get(timeout=timeout)
                    batch.append(signal_data)
                    
                    # Process batch if full or timeout reached
                    if len(batch) >= batch_size or (current_time - last_batch_time) >= batch_timeout:
                        self._process_batch(batch)
                        batch = []
                        last_batch_time = time.time()
                
                except queue.Empty:
                    # Timeout reached, process partial batch if any
                    if batch and (current_time - last_batch_time) >= batch_timeout:
                        self._process_batch(batch)
                        batch = []
                        last_batch_time = time.time()
                
            except Exception as e:
                logger.error(f"[ASYNC] Error in processing loop: {e}")
                time.sleep(0.5)
    
    def _process_batch(self, batch: List[Dict[str, Any]]) -> None:
        """
        Process a batch of signals.
        
        Args:
            batch: List of signal data dictionaries
        """
        for signal_data in batch:
            try:
                asset = signal_data.get('asset')
                start_time = time.time()
                
                # Call processing callback
                if self.on_signal_process:
                    self.on_signal_process(signal_data)
                
                # Track performance
                processing_time = time.time() - start_time
                self.total_processing_time += processing_time
                self.processed_count += 1
                
                # 🎯 ANTI-DUPLICATE: Remove from queued_assets after processing
                with self.processing_lock:
                    if asset in self.queued_assets:
                        del self.queued_assets[asset]
                
                if processing_time > 0.5:  # Log slow processing
                    logger.warning(f"[ASYNC] Slow signal processing: {asset} took {processing_time:.2f}s")
                
            except Exception as e:
                logger.error(f"[ASYNC] Failed to process signal: {e}")
                # 🎯 ANTI-DUPLICATE: Clean up on error
                asset = signal_data.get('asset')
                with self.processing_lock:
                    if asset in self.queued_assets:
                        del self.queued_assets[asset]
                self.failed_count += 1
    
    def get_queue_size(self) -> int:
        """Get current queue size."""
        return self.signal_queue.qsize()
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get processor statistics.
        
        Returns:
            Dictionary with performance metrics
        """
        with self.lock:
            avg_time = (self.total_processing_time / self.processed_count 
                       if self.processed_count > 0 else 0)
            
            # 🎯 ANTI-DUPLICATE: Include deduplication stats
            with self.processing_lock:
                queued_count = len(self.queued_assets)
            
            return {
                'processed_signals': self.processed_count,
                'failed_signals': self.failed_count,
                'queue_size': self.get_queue_size(),
                'queued_assets': queued_count,  # 🎯 NEW: How many assets have signals being processed
                'avg_processing_time': f"{avg_time*1000:.1f}ms",
                'running': self.running
            }
