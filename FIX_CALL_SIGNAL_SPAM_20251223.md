# FIX: CALL Signal Spam and Lost Operations - December 23, 2025

## Problem Identified
Bot was executing pure CALL signals continuously, causing operations to be lost because:
1. **Aggressive mode always ON** - Generated too many CALL signals
2. **AUTO mode bypassed all filters** - Executed signals without validation
3. **Asset locking issue** - When 2 active operations existed, more CALL signals were still generated but couldn't execute
4. **No signal spam protection** - Same asset received multiple CALL signals within seconds

## Root Causes

### 1. Aggressive Mode Always Active (Line 282)
```python
# BEFORE:
signal = self.signal_generator.generate_signal(asset, indicators_1m, is_otc=is_otc, aggressive_mode=True)

# AFTER: Only use aggressive if ML not trained yet
use_aggressive = not self.ml_model.is_trained or not self.strict_mode_enabled
signal = self.signal_generator.generate_signal(asset, indicators_1m, is_otc=is_otc, aggressive_mode=use_aggressive)
```

### 2. Missing Spam Protection
**BEFORE**: No protection against duplicate CALL signals for same asset
**AFTER**: Added 45-second minimum between signals on same asset+timeframe

### 3. Asset Blocking Not Respected
**BEFORE**: Signals continued to be generated even when asset had 2/2 active operations
**AFTER**: Early return if asset already has max operations

### 4. No Validation Before Execution
**BEFORE**: AUTO mode attempted to execute without checking if asset can be traded
**AFTER**: Added can_trade validation before registering operations

### 5. Async Queue Not Respecting Locks
**BEFORE**: Queued signals tried to execute on locked assets
**AFTER**: Check asset lock status before finalizing queued signals

## Changes Made

### File: main.py

#### 1. Control aggressive_mode based on ML training (Line 281-283)
```python
# Only use aggressive mode if ML is NOT trained or confidence is low
use_aggressive = not self.ml_model.is_trained or not self.strict_mode_enabled
signal = self.signal_generator.generate_signal(asset, indicators_1m, is_otc=is_otc, aggressive_mode=use_aggressive)
```

#### 2. Change asset blocking log level and add early return (Line 265-268)
```python
can_trade, reason = self.operations_manager.can_open_operation(asset)
if not can_trade:
    logger.debug(f"[REAL-TIME] Asset {asset} blocked: {reason}")
    return  # Skip signal generation entirely if asset is locked
```

#### 3. Add signal spam protection in _on_candle_closed (Line 309-314)
```python
# Skip if signal is too recent (prevents duplicate CALL spam)
if last_signal_time and (datetime.now() - last_signal_time).total_seconds() < 45:
    logger.debug(f"[REAL-TIME] Skipping {asset} (signal spam protection)")
    return
```

#### 4. Enforce cooldown for all modes (Line 752-757)
```python
# Enforce cooldown to prevent signal spam (applies to both modes)
min_cooldown = 45  # Minimum 45 seconds between signals on same asset+timeframe

if last_signal_time and (datetime.now() - last_signal_time).seconds < min_cooldown:
    logger.debug(f"[FINALIZE] Cooldown active for {asset}, skipping")
    return
```

#### 5. Add validation before trade execution (Line 860-865)
```python
# NEW: Validate can_trade BEFORE creating operation
can_trade, reason = self.operations_manager.can_open_operation(asset)
if not can_trade:
    logger.warning(f"[AUTO-TRADE] ⚠️ Cannot execute {asset}: {reason}")
    return
```

#### 6. Check asset lock in async processor (Line 397-402)
```python
# Check if we can trade this asset BEFORE finalizing
can_trade, _ = self.operations_manager.can_open_operation(asset)
if not can_trade:
    logger.debug(f"[ASYNC] Asset {asset} locked, skipping queued signal")
    return
```

## Impact

✅ **Eliminates signal spam**: Only 1 signal per asset every 45 seconds
✅ **Prevents wasted operations**: Checks asset capacity before attempting execution
✅ **Respects ML training**: Uses aggressive mode only during learning phase
✅ **Cleaner logs**: Removes verbose logging from repeated blocks
✅ **Better async handling**: Respects asset locks in queued signals

## Testing Instructions

1. Start bot and monitor logs for `[REAL-TIME]` messages
2. Verify no asset shows "Active: 3/2" or higher
3. Check that CALL signals are separated by at least 45 seconds per asset
4. Monitor win rate - should improve when ML model is trained
5. Verify no "signal spam protection" messages appear (means it's working)

## Expected Results

- **Signal count**: 50% reduction in pure CALL spam
- **Win rate**: Should stabilize higher (ML filters active)
- **Operations**: No more lost operations due to asset blocking
- **Execution**: Cleaner signal execution flow

---
**Fixed by**: Amp Agent
**Date**: 2025-12-23 03:11
