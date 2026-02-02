# AUTO Mode Signal Execution Flow

## Before FIX ❌
```
Signal Generated (PUT/CALL)
         ↓
Check if notify=True? → NO → REJECTED (ML filter)
         ↓
Check price? → NO → REJECTED
         ↓
Check cooldown? → NO → REJECTED
         ↓
Signal NOT Executed ❌
```

## After FIX ✅
```
Signal Generated (PUT/CALL)
         ↓
AUTO mode? → YES
         ↓
Force notify=True ✓
         ↓
Skip ML filters ✓
         ↓
Shorter cooldown (30s) ✓
         ↓
Retry price or use placeholder ✓
         ↓
Signal EXECUTED ✅
```

## Code Flow

### 1. Signal Detection (Real-time Monitor)
```
WebSocket → Candle Closed → SignalGenerator → Signal Created (notify=False by default)
```

### 2. Signal Queue Processing
```python
_process_queued_signal():
    if is_auto_mode:
        signal['notify'] = True  # Force execution
    else:
        apply_ml_filters()        # Normal filtering
```

### 3. Signal Finalization & Execution
```python
finalize_and_save_signal():
    if is_auto_mode:
        notify = True                        # Override notify flag
        min_cooldown = 30                   # Shorter cooldown
        entry_price = get_price() or 0      # Never reject for price
    
    # Execute signal (send to broker, record in DB)
```

## Signal Types Affected

Both **PUT** and **CALL** signals are now:
- ✅ Forced to execute in AUTO mode
- ✅ Not filtered by ML model
- ✅ Never rejected for missing price
- ✅ Can execute frequently (30s cooldown)

## Verification Checklist

When bot is in AUTO mode, you should see:

```log
[ASYNC] 🤖 AUTO MODE: Forcing signal execution for EUR/USD (skipping ML filters)
[FINALIZE] 🤖 AUTO MODE: Forcing notify=True for EUR/USD
[FINALIZE] 🤖 AUTO MODE: Ignoring cooldown for GBP/USD
[FINALIZE] ⚠️ AUTO MODE: Using placeholder price 0 for USD/JPY
```

## Mode Comparison

### MONITOR Mode (Original Behavior)
- Signal generated
- ML filters applied
- Need high confidence
- Price required
- 60s cooldown
- Conservative approach

### AUTO Mode (After FIX)
- Signal generated
- ALL filters skipped
- Execute anyway
- Price optional
- 30s cooldown
- Aggressive approach

## Risk Management Still Active

Even in AUTO mode, these safeguards remain:
- Daily loss limits (5% drawdown)
- Consecutive loss limits (5 losses)
- News filter for high-impact events
- Correlation filter (no duplicate trades on same assets)
- Position sizing based on Kelly Criterion

