# CRITICAL FIXES: AUTO MODE PUT SIGNALS NOT EXECUTING

**Date**: 2025-12-17  
**Issue**: Bot in AUTO mode generates PUT signals but doesn't execute them (only CALL signals execute)  
**Root Causes**: 2 critical bugs identified and fixed

---

## Problem Summary

From logs analysis:
- ✅ Signal generation working: `"✅ [Oscillator] OVERBOUGHT signal for PUT"` 
- ✅ Fallback logic working: `"✓ Fallback PUT in uptrend (RSI=73.3, trend-aligned)"`
- ✅ Signal queued: Signal gets to async processor
- ❌ **BUT**: Signal rejected by ML model and NOT retried in AUTO mode
- ❌ **Result**: Signal never executes, trade never placed

**Error messages in logs**:
```
ERROR - [MAINT] Error in maintenance loop: 'sqlite3.Row' object has no attribute 'get'
```

---

## Root Cause Analysis

### Issue 1: sqlite3.Row Objects Without Dict Conversion 🔴
**File**: `database.py` line 372  
**Method**: `get_signals_by_date()`

**Problem**:
- Returns Row objects instead of dict objects
- Row objects don't have `.get()` method like dicts
- ML model training fails with: `'sqlite3.Row' object has no attribute 'get'`

**Impact**:
- Maintenance loop crashes when retraining ML model
- ML model never retrains properly
- Model stays in inconsistent state

**Code Bug**:
```python
# BEFORE (line 372)
data = cursor.fetchall()
logger.info(f"Retrieved {len(data)} signals from {start_date}")
return data  # ❌ Returns Row objects

# AFTER (line 372)
data = cursor.fetchall()
logger.info(f"Retrieved {len(data)} signals from {start_date}")
return [dict(row) for row in data]  # ✅ Converts to dicts
```

---

### Issue 2: ML Model Rejects PUT Signals in AUTO Mode 🔴
**File**: `main.py` lines 450-456  
**Method**: `_process_queued_signal()`

**Problem**:
- When ML model rejects a signal (returns None), the code immediately returns
- In AUTO mode, trend-aligned signals should ALWAYS execute
- No fallback to original signal when ML rejects

**Impact**:
- AUTO mode can't override ML decisions
- PUT signals rejected by ML are lost
- Only CALL signals that ML approves get through

**Code Bug**:
```python
# BEFORE (line 454)
if signal_data is None:
    logger.info(f"[ASYNC] Signal filtered by ML model...")
    return  # ❌ Rejects signal regardless of AUTO mode

# AFTER (lines 454-468)
if adjusted_signal is None:
    if is_auto_mode:
        logger.info(f"[ASYNC] 🤖 AUTO MODE: ML model rejected signal, but using original signal")
        signal_data['ml_probability'] = 0.50
        signal_data['ml_model_used'] = 'skipped_in_auto_mode'
        signal_data['trend_aligned'] = True  # Force execution
    else:
        logger.info(f"[ASYNC] Signal filtered by ML model...")
        return
else:
    signal_data = adjusted_signal
```

---

### Issue 3: trend_aligned Flag Never Set on Fallback Signals 🟡
**File**: `main.py` lines 343-347  
**Method**: `_on_candle_closed()`

**Problem**:
- Fallback signals created but `trend_aligned=True` not set
- Later code checks for `trend_aligned` flag to skip ML filtering
- Without this flag, trend-aligned signals treated as regular signals

**Impact**:
- Fallback PUT/CALL signals get filtered by ML model
- Even when trend is correct, ML model can still reject them
- In AUTO mode, they should execute anyway

**Code Bug**:
```python
# BEFORE (line 346)
signal = {'asset': asset, 'direction': 'PUT', 'confidence': 0.55, 'expiration_minutes': 1}
# ❌ No trend_aligned flag

# AFTER (line 346)
signal = {'asset': asset, 'direction': 'PUT', 'confidence': 0.55, 'expiration_minutes': 1, 'trend_aligned': True}
# ✅ Marks as trend-aligned
```

---

### Issue 4: signal_data.get() on None After ML Rejection 🟡
**File**: `main.py` line 454  
**Method**: `_process_queued_signal()`

**Problem**:
- If ML returns None, trying to call `.get()` on None crashes
- Code stored original direction AFTER ML call, not before

**Impact**:
- Confusing error message when signal rejected
- Variable used after being set to None

**Code Bug**:
```python
# BEFORE (lines 451-454)
signal_data = self.ml_model.evaluate_and_adjust_signal(signal_data, indicators_1m)
if signal_data is None:
    logger.info(f"Signal filtered... (original direction: {signal_data.get('direction')})")
    # ❌ Calling .get() on None!

# AFTER (lines 451-455)
original_direction = signal_data.get('direction', 'UNKNOWN')  # Save BEFORE
adjusted_signal = self.ml_model.evaluate_and_adjust_signal(signal_data, indicators_1m)
if adjusted_signal is None:
    logger.info(f"Signal filtered... (original direction: {original_direction})")
    # ✅ Using saved value
```

---

## Files Fixed

### 1. `database.py`
- **Line 372**: Convert Row objects to dicts in `get_signals_by_date()`
- **Impact**: ML model training now works without crashes

### 2. `main.py` 
- **Lines 343, 346**: Add `trend_aligned=True` to fallback signals
- **Lines 451-468**: Handle ML rejection in AUTO mode with fallback
- **Impact**: PUT signals execute in AUTO mode even if ML rejects them

---

## Testing Steps

### Test 1: Verify ML Model Training Works
```
1. Run bot in AUTO mode for 3+ minutes
2. Check logs for: "[MAINT] 🧠 Retraining ML model..."
3. Should NOT see: "Error in maintenance loop: 'sqlite3.Row' object has no attribute 'get'"
4. ✅ Training should complete without errors
```

### Test 2: Verify PUT Signals Execute in AUTO Mode
```
1. Watch for "OVERBOUGHT signal for PUT" in logs
2. Check for "Fallback PUT in uptrend" message
3. Should see: "✅ [Oscillator] OVERBOUGHT signal for PUT"
4. Should see: "✓ Fallback PUT in uptrend (RSI=73.3, trend-aligned)"
5. Should see trade execution: "[TRADE_EXEC] ✅ PUT button clicked successfully!"
6. ✅ Trade should be placed successfully
```

### Test 3: Verify AUTO Mode Overrides ML
```
1. Watch for signal generation
2. Look for: "[ML-DECISION] PUT signal approved" OR ML rejection
3. In AUTO mode, should see: "🤖 AUTO MODE: ML model rejected signal, but using original signal"
4. Should still execute the trade
5. ✅ Trade executes even if ML rejects it
```

---

## Expected Behavior After Fixes

### AUTO Mode Flow (Corrected)
```
1. Signal generated (RSI > 65 → PUT)
   ↓
2. Signal marked with trend_aligned=True
   ↓
3. Signal queued to async processor
   ↓
4. ML model evaluates signal
   ↓
5a. ML approves → Execute trade ✅
   OR
5b. ML rejects BUT is_auto_mode=True → Execute anyway ✅
   (Non-AUTO mode: rejected signal is discarded)
```

### WIN RATE Impact
- **Before**: Only ML-approved signals executed → Lower volume, higher false confidence
- **After**: Trend-aligned signals always execute in AUTO mode → Higher volume, better statistics for model training

---

## Summary Table

| Issue | File | Line | Before | After | Impact |
|-------|------|------|--------|-------|--------|
| sqlite3.Row crashes ML | database.py | 372 | `return data` | `return [dict(row) for row in data]` | ML training now works |
| ML rejects in AUTO | main.py | 454 | `return` (reject) | Skip ML in AUTO mode | PUT signals execute |
| trend_aligned not set | main.py | 346 | No flag | `'trend_aligned': True` | AUTO mode knows which signals are trend-aligned |
| .get() on None | main.py | 454 | Save after ML | Save before ML | Better error messages |

---

## Verification Commands

```bash
# Check if fixes applied
grep -n "return \[dict(row)" database.py  # Should show line 372
grep -n "trend_aligned.*True" main.py     # Should show lines 343, 346, 461

# Run bot and monitor
python main.py 2>&1 | grep -E "PUT|CALL|AUTO|Error"

# Look for success patterns
python main.py 2>&1 | grep "✅.*PUT"
python main.py 2>&1 | grep "🤖 AUTO MODE"
```

---

## Version History
- **v1.0** (2025-12-17): Initial identification and fixes for AUTO mode PUT signal execution failure
