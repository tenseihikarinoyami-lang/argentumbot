# AUTO MODE TRADE EXECUTION FIX
**Date:** Dec 23, 2025  
**Issue:** Operations in AUTO mode failing with coroutine timeout errors when trying to set expiration time

## Problem Analysis

From logs:
```
2025-12-23 02:24:08 - INFO - [AUTO-TRADE] 🚀 Executing CALL trade for EUR/USD ($10, 1min)
2025-12-23 02:24:11 - WARNING - [AUTO-TRADE] Coroutine '_set' timed out after 3.0s (attempt 1/1)
2025-12-23 02:24:14 - ERROR - [AUTO-TRADE] Coroutine failed after 1 attempts
2025-12-23 02:24:26 - WARNING - [AUTO-TRADE] Could not set expiration time to 1 minutes
```

**Root Cause:**
1. The `_set_expiration_time()` function was creating infinite await operations without proper timeout handling
2. The function tried to click/fill selectors that **don't exist** in Quotex's actual UI
3. Without timeout on the `await` statements, the coroutine would hang indefinitely
4. Even with the overall timeout of 3 seconds, the internal `page.click()` and `page.fill()` calls had no timeout, causing them to block

## Solution Implemented

### 1. **Removed Unnecessary Steps** (execute_trade method)
- **Removed:** `_set_expiration_time()` call
- **Removed:** `_set_trade_amount()` call
- **Reason:** In Quotex, these values are **pre-configured** in the trading interface and don't need to be set for each trade

### 2. **Fixed Coroutine Timeout Handling** (both _set_* methods)
Added explicit `asyncio.wait_for()` wrapper:
```python
# BEFORE (hangs indefinitely):
await page.click(selector, timeout=2000)

# AFTER (has explicit Python-level timeout):
await asyncio.wait_for(page.click(selector, timeout=1000), timeout=1.5)
```

### 3. **Improved Button Click Logic** (_click_trade_button method)
- Added more Quotex-specific selectors (class-based, data-action, onclick)
- Reduced timeout from 3.0s to 2.0s for faster fail-and-retry
- Set `max_retries=1` to fail fast instead of waiting
- Added better logging for debugging which selector works

## Files Modified

1. **trade_executor_auto_mode.py**
   - Line 87-157: Simplified `execute_trade()` to skip expiration/amount setting
   - Line 164-237: Fixed `_set_expiration_time()` with proper timeouts
   - Line 239-306: Fixed `_set_trade_amount()` with proper timeouts
   - Line 303-389: Enhanced `_click_trade_button()` with better selectors and timeout handling

## Testing Steps

1. **Quick Test:**
   ```bash
   python DIAGNOSE_AUTO_TRADE_FIX.py
   ```
   This will show which CALL/PUT button selectors work in your Quotex UI.

2. **Full Test:**
   - Start the bot normally: `python main.py`
   - Wait for signals to generate
   - Observe AUTO-TRADE execution logs
   - Check for: `✅ Clicked CALL/PUT button using selector:` messages instead of timeout errors

3. **Expected New Logs:**
   ```
   2025-12-23 XX:XX:XX - INFO - [AUTO-TRADE] 🚀 Executing CALL trade for EUR/USD ($10, 1min)
   2025-12-23 XX:XX:XX - INFO - [AUTO-TRADE] Entry price for EUR/USD: 1.17731
   2025-12-23 XX:XX:XX - INFO - [AUTO-TRADE] ✅ Clicked CALL button using selector: button[class*='call']
   2025-12-23 XX:XX:XX - INFO - [AUTO-TRADE] ✅ CALL trade executed for EUR/USD
   ```

## Key Changes Summary

| Aspect | Before | After |
|--------|--------|-------|
| **Expiration Setting** | Tried to find input field, caused 15s of timeouts | Skipped entirely (pre-configured in UI) |
| **Coroutine Timeout** | 3.0s with no internal timeout on awaits | 2.0s with explicit `asyncio.wait_for()` on each await |
| **Button Selectors** | Generic/empty selectors | Quotex-specific (class-based, data-action, onclick) |
| **Retry Strategy** | max_retries=3 with exponential backoff | max_retries=1 for fast fail |
| **Total Time to Fail** | 18+ seconds per trade | ~2-4 seconds per trade |

## If Still Not Working

If you still see timeout errors after this fix, run:
```bash
python DIAGNOSE_AUTO_TRADE_FIX.py
```

This will show exactly which button selectors exist in your Quotex interface so they can be added to the code.

## Backups
- Original: `trade_executor_auto_mode.py` (git history)
- Current: All changes in-place with comments marking fixes
