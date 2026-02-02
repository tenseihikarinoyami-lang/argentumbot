"""
Active Operations Manager - Controls operation limits and asset blocking
Ensures 1-2 operations max per asset and prevents asset switching during active trades
"""

import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from logger_config import setup_logger

logger = setup_logger(__name__)


class ActiveOperationsManager:
    """
    Manages active operations per asset with strict limits.
    
    Features:
    - Maximum 1-2 active operations per asset
    - Blocks asset switching while operations are active
    - Tracks operation directions and enforces trend alignment
    - Provides professional trader decision making
    """
    
    def __init__(self, max_operations_per_asset: int = 2, operation_timeout_minutes: int = 5):
        """
        Initialize operations manager.
        
        Args:
            max_operations_per_asset: Maximum concurrent operations per asset (1-2)
            operation_timeout_minutes: Maximum operation duration before auto-close
        """
        self.max_operations_per_asset = max(1, min(2, max_operations_per_asset))
        self.operation_timeout_minutes = operation_timeout_minutes
        
        # Track active operations: {asset: [{id, direction, entry_time, entry_price}, ...]}
        self.active_operations: Dict[str, List[Dict]] = {}
        
        # Track asset locks: {asset: locked_time}
        self.asset_locks: Dict[str, datetime] = {}
        
        # Thread safety
        self.lock = threading.RLock()
        
        logger.info(f"[OP-MANAGER] Initialized with max {self.max_operations_per_asset} operations per asset")
    
    def can_open_operation(self, asset: str) -> Tuple[bool, str]:
        """
        Check if a new operation can be opened for an asset.
        
        Args:
            asset: Asset symbol
            
        Returns:
            Tuple of (can_open: bool, reason: str)
        """
        with self.lock:
            # Clean up expired operations
            self._cleanup_expired_operations(asset)
            
            # Check active operation count (only active ones count)
            active_ops = len([op for op in self.active_operations.get(asset, []) if op['status'] == 'active'])
            if active_ops >= self.max_operations_per_asset:
                return False, f"Asset {asset} already has {active_ops}/{self.max_operations_per_asset} active operations"
            
            return True, "OK"
    
    def add_operation(self, asset: str, operation_id: str, direction: str, 
                      entry_price: float, expiration_minutes: int) -> bool:
        """
        Register a new active operation.
        
        Args:
            asset: Asset symbol
            operation_id: Unique operation ID
            direction: 'CALL' or 'PUT'
            entry_price: Entry price for the operation
            expiration_minutes: Expected expiration time in minutes
            
        Returns:
            True if operation was added, False otherwise
        """
        with self.lock:
            # Verify we can add
            can_add, reason = self.can_open_operation(asset)
            if not can_add:
                logger.warning(f"[OP-MANAGER] Cannot add operation for {asset}: {reason}")
                return False
            
            # Create operation record
            operation = {
                'id': operation_id,
                'direction': direction.upper(),
                'entry_price': entry_price,
                'entry_time': datetime.now(),
                'expiration_minutes': expiration_minutes,
                'status': 'active'
            }
            
            if asset not in self.active_operations:
                self.active_operations[asset] = []
            
            self.active_operations[asset].append(operation)
            
            # Lock the asset
            self.asset_locks[asset] = datetime.now()
            
            logger.info(f"[OP-MANAGER] ✅ Operation {operation_id} added for {asset}")
            logger.info(f"[OP-MANAGER] 🔒 Asset {asset} locked | Active ops: {len(self.active_operations[asset])}/{self.max_operations_per_asset}")
            
            return True
    
    def close_operation(self, asset: str, operation_id: str, exit_price: float, 
                       result: str) -> bool:
        """
        Mark operation as closed.
        
        Args:
            asset: Asset symbol
            operation_id: Operation ID to close
            exit_price: Exit price
            result: 'win', 'loss', or 'draw'
            
        Returns:
            True if operation was closed
        """
        with self.lock:
            if asset not in self.active_operations:
                logger.warning(f"[OP-MANAGER] No operations for {asset}")
                return False
            
            ops = self.active_operations[asset]
            for op in ops:
                if op['id'] == operation_id:
                    op['status'] = 'closed'
                    op['exit_price'] = exit_price
                    op['result'] = result
                    op['close_time'] = datetime.now()
                    
                    duration = (op['close_time'] - op['entry_time']).total_seconds() / 60
                    logger.info(f"[OP-MANAGER] ✅ Operation {operation_id} closed: {result.upper()} (Duration: {duration:.1f}min)")
                    
                    # Check if we can unlock the asset
                    active_count = len([op for op in ops if op['status'] == 'active'])
                    if active_count == 0:
                        if asset in self.asset_locks:
                            del self.asset_locks[asset]
                        logger.info(f"[OP-MANAGER] 🔓 Asset {asset} unlocked")
                    
                    return True
            
            logger.warning(f"[OP-MANAGER] Operation {operation_id} not found for {asset}")
            return False
    
    def get_active_operations(self, asset: str) -> List[Dict]:
        """
        Get active operations for an asset.
        
        Args:
            asset: Asset symbol
            
        Returns:
            List of active operations
        """
        with self.lock:
            self._cleanup_expired_operations(asset)
            if asset not in self.active_operations:
                return []
            return [op for op in self.active_operations[asset] if op['status'] == 'active']
    
    def get_last_operation_direction(self, asset: str) -> Optional[str]:
        """
        Get the direction of the last completed operation.
        Useful for avoiding consecutive same-direction trades.
        
        Args:
            asset: Asset symbol
            
        Returns:
            'CALL', 'PUT', or None if no completed operations
        """
        with self.lock:
            if asset not in self.active_operations:
                return None
            
            # Find last closed operation with result
            for op in reversed(self.active_operations[asset]):
                if op['status'] == 'closed' and 'result' in op:
                    return op['direction']
            
            return None
    
    def should_skip_same_direction(self, asset: str, proposed_direction: str) -> bool:
        """
        Check if we should skip this signal due to direction rules.
        Prevents consecutive operations in same direction for risk management.
        
        Args:
            asset: Asset symbol
            proposed_direction: Proposed trade direction ('CALL' or 'PUT')
            
        Returns:
            True if we should skip this operation
        """
        with self.lock:
            last_direction = self.get_last_operation_direction(asset)
            if last_direction and last_direction == proposed_direction.upper():
                logger.warning(f"[OP-MANAGER] ⚠️ Skipping {proposed_direction} for {asset}: last operation was also {last_direction}")
                return True
            return False
    
    def is_asset_locked(self, asset: str) -> bool:
        """
        Check if asset is currently locked due to active operations.
        
        Args:
            asset: Asset symbol
            
        Returns:
            True if asset is locked
        """
        with self.lock:
            self._cleanup_expired_operations(asset)
            return asset in self.asset_locks
    
    def get_locked_assets(self) -> List[str]:
        """
        Get all currently locked assets.
        
        Returns:
            List of asset symbols
        """
        with self.lock:
            # Clean up all assets
            for asset in list(self.asset_locks.keys()):
                self._cleanup_expired_operations(asset)
            
            return list(self.asset_locks.keys())
    
    def _cleanup_expired_operations(self, asset: str) -> None:
        """
        Clean up expired operations and unlock asset if needed.
        
        Args:
            asset: Asset symbol
        """
        if asset not in self.active_operations:
            return
        
        now = datetime.now()
        ops = self.active_operations[asset]
        expired_ops = []
        
        for op in ops:
            if op['status'] == 'active':
                entry_time = op['entry_time']
                expiration = entry_time + timedelta(minutes=op['expiration_minutes'] + 2)  # +2min grace
                
                if now > expiration:
                    op['status'] = 'expired'
                    op['close_time'] = now
                    expired_ops.append(op['id'])
        
        if expired_ops:
            logger.warning(f"[OP-MANAGER] ⚠️ Auto-closed {len(expired_ops)} expired operations for {asset}")
        
        # Check if we can unlock
        active_count = len([op for op in ops if op['status'] == 'active'])
        if active_count == 0 and asset in self.asset_locks:
            del self.asset_locks[asset]
            logger.info(f"[OP-MANAGER] 🔓 Asset {asset} unlocked (no active operations)")
    
    def get_status_report(self) -> str:
        """
        Generate a status report of all active operations.
        
        Returns:
            Formatted status string
        """
        with self.lock:
            report_lines = ["[OP-MANAGER] Status Report:"]
            
            if not self.active_operations:
                report_lines.append("  No active operations")
                return "\n".join(report_lines)
            
            for asset, ops in self.active_operations.items():
                active = [op for op in ops if op['status'] == 'active']
                closed = [op for op in ops if op['status'] == 'closed']
                
                if active or closed:
                    report_lines.append(f"\n  {asset}:")
                    report_lines.append(f"    Active: {len(active)}/{self.max_operations_per_asset}")
                    report_lines.append(f"    Closed: {len(closed)}")
                    
                    for op in active:
                        duration = (datetime.now() - op['entry_time']).total_seconds() / 60
                        report_lines.append(f"      - {op['id']}: {op['direction']} @ {op['entry_price']:.5f} ({duration:.1f}min)")
            
            locked_assets = self.get_locked_assets()
            if locked_assets:
                report_lines.append(f"\n  🔒 Locked Assets: {', '.join(locked_assets)}")
            
            return "\n".join(report_lines)
    
    def reset_asset(self, asset: str) -> None:
        """
        Force reset an asset (emergency use only).
        
        Args:
            asset: Asset symbol
        """
        with self.lock:
            if asset in self.active_operations:
                del self.active_operations[asset]
            if asset in self.asset_locks:
                del self.asset_locks[asset]
            logger.warning(f"[OP-MANAGER] 🔴 Asset {asset} was forcefully reset")
