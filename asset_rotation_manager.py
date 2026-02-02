"""
Asset Rotation Manager - Controls asset cycling with operation limits
Implements 3-trade max per asset rotation cycle and blocks asset switching during active trades
"""

import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from logger_config import setup_logger

logger = setup_logger(__name__)


class AssetRotationManager:
    """
    Manages asset rotation cycles with strict operation limits.
    
    Features:
    - Maximum 3 operations per asset per rotation cycle
    - Minimum 5 minutes per rotation (unless all operations complete earlier)
    - Prevents asset switching while rotation is active
    - Tracks which operations are ML-approved
    - Only executes operations with ML confidence > threshold
    """
    
    def __init__(self, max_operations_per_rotation: int = 3, ml_confidence_threshold: float = 0.65, 
                 min_rotation_duration_minutes: int = 5):
        """
        Initialize asset rotation manager.
        
        Args:
            max_operations_per_rotation: Maximum operations per asset in one rotation (default: 3)
            ml_confidence_threshold: Minimum ML confidence to execute (default: 0.65 = 65%)
            min_rotation_duration_minutes: Minimum time to stay on asset (default: 5 minutes)
        """
        self.max_operations_per_rotation = max_operations_per_rotation
        self.ml_confidence_threshold = ml_confidence_threshold
        self.min_rotation_duration_minutes = min_rotation_duration_minutes
        
        # Current rotation tracking: {asset: {'operations_count': int, 'start_time': datetime}}
        self.asset_rotation_state: Dict[str, Dict] = {}
        
        # Active operations per asset: {asset: [{id, direction, entry_time, status, ml_confidence}, ...]}
        self.active_operations: Dict[str, List[Dict]] = {}
        
        # Asset locks during active operations: {asset: lock_time}
        self.asset_locks: Dict[str, datetime] = {}
        
        # Thread safety
        self.lock = threading.RLock()
        
        logger.info(f"[ROTATION-MGR] Initialized: Max {max_operations_per_rotation} ops/rotation | Min duration: {min_rotation_duration_minutes}min | ML threshold: {ml_confidence_threshold*100:.0f}%")
    
    def can_trade_asset(self, asset: str) -> Tuple[bool, str]:
        """
        Check if an asset can be traded (rotation limit not reached).
        Note: Multiple operations can be active simultaneously on the same asset.
        
        Args:
            asset: Asset symbol
            
        Returns:
            Tuple of (can_trade: bool, reason: str)
        """
        with self.lock:
            # Check rotation operation count (total in this cycle, not just active)
            rotation_ops = self.asset_rotation_state.get(asset, {}).get('operations_count', 0)
            if rotation_ops >= self.max_operations_per_rotation:
                return False, f"Asset {asset} reached rotation limit ({rotation_ops}/{self.max_operations_per_rotation})"
            
            return True, "OK"
    
    def can_execute_signal(self, asset: str, ml_confidence: float) -> Tuple[bool, str]:
        """
        Check if a signal can be executed (requires ML approval + rotation availability).
        
        Args:
            asset: Asset symbol
            ml_confidence: ML model confidence score (0.0 to 1.0)
            
        Returns:
            Tuple of (can_execute: bool, reason: str)
        """
        with self.lock:
            # Check ML confidence threshold
            if ml_confidence < self.ml_confidence_threshold:
                return False, f"ML confidence {ml_confidence*100:.1f}% below threshold {self.ml_confidence_threshold*100:.0f}%"
            
            # Check asset availability
            can_trade, reason = self.can_trade_asset(asset)
            if not can_trade:
                return False, reason
            
            return True, "APPROVED"
    
    def register_operation(self, asset: str, operation_id: str, direction: str, 
                          entry_price: float, ml_confidence: float, 
                          timeframe_minutes: int = 5) -> bool:
        """
        Register a new operation for an asset.
        
        Args:
            asset: Asset symbol
            operation_id: Unique operation ID
            direction: 'CALL' or 'PUT'
            entry_price: Entry price
            ml_confidence: ML confidence score for this operation
            timeframe_minutes: Operation timeframe
            
        Returns:
            True if operation was registered
        """
        with self.lock:
            # Verify we can execute
            can_exec, reason = self.can_execute_signal(asset, ml_confidence)
            if not can_exec:
                logger.warning(f"[ROTATION-MGR] Cannot execute {operation_id} for {asset}: {reason}")
                return False
            
            # Initialize asset rotation state if needed
            if asset not in self.asset_rotation_state:
                self.asset_rotation_state[asset] = {
                    'operations_count': 0,
                    'start_time': datetime.now(),
                    'max_reached': False
                }
            
            # Create operation record
            operation = {
                'id': operation_id,
                'direction': direction.upper(),
                'entry_price': entry_price,
                'entry_time': datetime.now(),
                'ml_confidence': ml_confidence,
                'timeframe_minutes': timeframe_minutes,
                'status': 'active'
            }
            
            # Add to active operations
            if asset not in self.active_operations:
                self.active_operations[asset] = []
            
            self.active_operations[asset].append(operation)
            
            # Increment rotation counter
            self.asset_rotation_state[asset]['operations_count'] += 1
            
            # Lock the asset (prevent switching while operation is active)
            self.asset_locks[asset] = datetime.now()
            
            ops_count = self.asset_rotation_state[asset]['operations_count']
            logger.info(f"[ROTATION-MGR] ✅ Operation {operation_id} registered for {asset}")
            logger.info(f"[ROTATION-MGR] 📊 {asset}: {ops_count}/{self.max_operations_per_rotation} ops in rotation")
            logger.info(f"[ROTATION-MGR] 🔒 {asset} LOCKED until all operations complete")
            logger.info(f"[ROTATION-MGR] 🤖 ML Confidence: {ml_confidence*100:.1f}%")
            
            if ops_count >= self.max_operations_per_rotation:
                self.asset_rotation_state[asset]['max_reached'] = True
                logger.warning(f"[ROTATION-MGR] ⚠️ ROTATION LIMIT REACHED for {asset} ({ops_count}/{self.max_operations_per_rotation})")
            
            return True
    
    def close_operation(self, asset: str, operation_id: str, result: str, 
                       exit_price: float) -> bool:
        """
        Mark operation as closed and check if asset should be unlocked.
        
        Args:
            asset: Asset symbol
            operation_id: Operation ID
            result: 'win', 'loss', or 'draw'
            exit_price: Exit price
            
        Returns:
            True if operation was closed
        """
        with self.lock:
            if asset not in self.active_operations:
                logger.warning(f"[ROTATION-MGR] No operations for {asset}")
                return False
            
            # Find and close operation
            for op in self.active_operations[asset]:
                if op['id'] == operation_id:
                    op['status'] = 'closed'
                    op['exit_price'] = exit_price
                    op['result'] = result
                    op['close_time'] = datetime.now()
                    
                    duration = (op['close_time'] - op['entry_time']).total_seconds() / 60
                    logger.info(f"[ROTATION-MGR] ✅ Operation {operation_id} closed: {result.upper()} ({duration:.1f}min)")
                    
                    # Check if all operations for this asset are closed
                    active_ops = [op for op in self.active_operations[asset] 
                                 if op['status'] == 'active']
                    
                    if len(active_ops) == 0:
                        # All operations complete, unlock asset
                        if asset in self.asset_locks:
                            del self.asset_locks[asset]
                        logger.info(f"[ROTATION-MGR] 🔓 Asset {asset} UNLOCKED - ready for next rotation")
                    
                    return True
            
            logger.warning(f"[ROTATION-MGR] Operation {operation_id} not found for {asset}")
            return False
    
    def get_locked_assets(self) -> List[str]:
        """
        Get list of assets currently locked (have active operations).
        
        Returns:
            List of locked asset symbols
        """
        with self.lock:
            locked = []
            for asset in list(self.asset_locks.keys()):
                active_ops = [op for op in self.active_operations.get(asset, []) 
                             if op['status'] == 'active']
                if len(active_ops) > 0:
                    locked.append(asset)
                else:
                    # Cleanup if no active ops
                    del self.asset_locks[asset]
            
            return locked
    
    def get_active_operations(self, asset: str) -> List[Dict]:
        """
        Get list of active operations for an asset.
        
        Args:
            asset: Asset symbol
            
        Returns:
            List of active operations
        """
        with self.lock:
            if asset not in self.active_operations:
                return []
            return [op for op in self.active_operations[asset] 
                   if op['status'] == 'active']
    
    def get_rotation_progress(self, asset: str) -> Dict:
        """
        Get current rotation progress for an asset.
        
        Args:
            asset: Asset symbol
            
        Returns:
            Dictionary with rotation stats
        """
        with self.lock:
            if asset not in self.asset_rotation_state:
                return {
                    'asset': asset,
                    'operations_count': 0,
                    'max_operations': self.max_operations_per_rotation,
                    'remaining': self.max_operations_per_rotation,
                    'is_locked': False,
                    'rotation_complete': False
                }
            
            state = self.asset_rotation_state[asset]
            ops_count = state['operations_count']
            
            return {
                'asset': asset,
                'operations_count': ops_count,
                'max_operations': self.max_operations_per_rotation,
                'remaining': max(0, self.max_operations_per_rotation - ops_count),
                'is_locked': self._is_asset_locked(asset),
                'rotation_complete': ops_count >= self.max_operations_per_rotation
            }
    
    def reset_asset_rotation(self, asset: str) -> None:
        """
        Reset rotation counter for an asset (after rotation cycle completes).
        
        Args:
            asset: Asset symbol
        """
        with self.lock:
            if asset in self.asset_rotation_state:
                old_count = self.asset_rotation_state[asset]['operations_count']
                self.asset_rotation_state[asset] = {
                    'operations_count': 0,
                    'start_time': datetime.now(),
                    'max_reached': False
                }
                logger.info(f"[ROTATION-MGR] 🔄 Rotation reset for {asset} (was {old_count}/{self.max_operations_per_rotation})")
    
    def can_switch_asset(self, current_asset: str, target_asset: str) -> Tuple[bool, str]:
        """
        Check if we can switch from current asset to target asset.
        
        This ensures:
        1. Minimum rotation duration has been met (5 minutes) OR max operations completed
        2. All operations for current asset are complete
        3. Target asset has no active operations
        4. Target asset rotation is not complete
        
        Args:
            current_asset: Currently trading asset
            target_asset: Desired target asset
            
        Returns:
            Tuple of (can_switch: bool, reason: str)
        """
        with self.lock:
            # Check minimum rotation duration for current asset OR max operations completed
            if current_asset in self.asset_rotation_state:
                state = self.asset_rotation_state[current_asset]
                rotation_start = state.get('start_time', datetime.now())
                elapsed_minutes = (datetime.now() - rotation_start).total_seconds() / 60
                operations_count = state.get('operations_count', 0)
                
                # Can switch ONLY if time passed (strict 5 minutes per user request)
                # "quiero que el bot se mantenga analizando activos por 5 minutos antes de rotar"
                time_passed = elapsed_minutes >= self.min_rotation_duration_minutes
                
                if not time_passed:
                    remaining_time = self.min_rotation_duration_minutes - elapsed_minutes
                    return False, f"Cannot switch: {current_asset} needs {remaining_time:.1f}min more (Strict 5min rule)"
            
            # Check if current asset is locked (has active operations)
            if self._is_asset_locked(current_asset):
                active_ops = [op for op in self.active_operations.get(current_asset, []) 
                             if op['status'] == 'active']
                return False, f"Cannot switch: {current_asset} has {len(active_ops)} active operations"
            
            # Check if target asset is locked
            if self._is_asset_locked(target_asset):
                active_ops = [op for op in self.active_operations.get(target_asset, []) 
                             if op['status'] == 'active']
                return False, f"Cannot switch: {target_asset} has {len(active_ops)} active operations"
            
            # Check if target asset rotation is complete
            rotation_info = self.get_rotation_progress(target_asset)
            if rotation_info['rotation_complete']:
                return False, f"Cannot switch: {target_asset} has completed rotation ({rotation_info['operations_count']}/{self.max_operations_per_rotation})"
            
            return True, "OK"
    
    def _is_asset_locked(self, asset: str) -> bool:
        """
        Internal: Check if asset is locked.
        
        Args:
            asset: Asset symbol
            
        Returns:
            True if locked
        """
        return asset in self.asset_locks
    
    def get_status_report(self) -> str:
        """
        Generate comprehensive status report.
        
        Returns:
            Formatted status string
        """
        with self.lock:
            lines = ["[ROTATION-MGR] Status Report:"]
            
            if not self.asset_rotation_state and not self.active_operations:
                lines.append("  No active rotations")
                return "\n".join(lines)
            
            # Report per asset
            for asset in set(list(self.asset_rotation_state.keys()) + 
                            list(self.active_operations.keys())):
                state = self.asset_rotation_state.get(asset, {})
                ops = self.active_operations.get(asset, [])
                
                ops_count = state.get('operations_count', 0)
                active_ops = [op for op in ops if op['status'] == 'active']
                closed_ops = [op for op in ops if op['status'] == 'closed']
                
                lock_status = "🔒 LOCKED" if asset in self.asset_locks else "🔓 UNLOCKED"
                rotation_status = "✅ COMPLETE" if ops_count >= self.max_operations_per_rotation else "📊 IN PROGRESS"
                
                lines.append(f"\n  {asset}: {lock_status} | {rotation_status}")
                lines.append(f"    Rotation: {ops_count}/{self.max_operations_per_rotation}")
                lines.append(f"    Active: {len(active_ops)} | Closed: {len(closed_ops)}")
                
                if active_ops:
                    for op in active_ops:
                        elapsed = (datetime.now() - op['entry_time']).total_seconds() / 60
                        lines.append(f"      - {op['id']}: {op['direction']} @ {op['entry_price']:.5f} (ML:{op['ml_confidence']*100:.0f}% | {elapsed:.1f}m)")
            
            locked_assets = self.get_locked_assets()
            if locked_assets:
                lines.append(f"\n  🔒 Currently Locked: {', '.join(locked_assets)}")
            
            return "\n".join(lines)
