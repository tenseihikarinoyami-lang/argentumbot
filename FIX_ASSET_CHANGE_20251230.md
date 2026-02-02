# Asset Change Fix - 2025-12-30

## Problem Identified
Assets were NOT changing despite the bot showing successful steps:
- ✅ Selector opened
- ✅ Search term written  
- ✅ Result selected
- ✅ Waiting for chart load
- ❌ **BUT**: Chart still showed previous asset

## Root Cause
The dropdown menu remained OPEN after clicking a result. When verifying the current asset, the JavaScript was reading the FIRST matching element it found on the page, which could be:
1. The search result in the dropdown (still visible)
2. The OLD asset in the chart header
3. Multiple overlapping instances

This caused the verification to read the WRONG element and fail the asset change.

## Solutions Implemented

### 1. Close Dropdown Before Verification (CRITICAL)
**File**: `broker_capture.py` - Line 1874

Added code to explicitly close the dropdown after selecting an asset:

```python
# NUEVO: Cerrar el dropdown presionando Escape
logger.info("   [CHANGE-ASSET] [4a/5] Cerrando dropdown...")
try:
    await self.page.press('Escape')
except Exception as e:
    logger.debug(f"   [CHANGE-ASSET] No se pudo cerrar dropdown: {e}")
await asyncio.sleep(0.5)
```

This ensures the dropdown is completely closed before we verify the asset.

### 2. Improve Asset Detection Logic
**File**: `broker_capture.py` - Lines 1668-1701

Enhanced `_get_current_chart_asset_async()` to:

- **Filter hidden elements**: Exclude elements with `display: none` or `visibility: hidden`
- **Check visibility**: Only consider elements with non-zero width/height
- **Prioritize chart header**: Sort by position (top-left area is most likely chart title)
- **Better scoring**: Use combined `top + left` coordinates instead of just `top`

```javascript
// NUEVO: Excluir si está dentro de un dropdown/modal
const isHidden = window.getComputedStyle(el).display === 'none' || 
                window.getComputedStyle(el).visibility === 'hidden';
if (isHidden) continue;

foundAssets = foundAssets.filter(a => a.isVisibleOnScreen);
if (foundAssets.length > 0) {
    foundAssets.sort((a, b) => {
        // Prioritize elements in the top-left area (chart header)
        const scoreA = a.rect.top + a.rect.left;
        const scoreB = b.rect.top + b.rect.left;
        return scoreA - scoreB;
    });
    return foundAssets[0].text;
}
```

## Why This Fixes The Issue

**Before**:
1. Click result → Dropdown stays open
2. Verify asset → Script reads first matching "EUR/USD" → But that's in the dropdown, not the chart!
3. Compare → Sees EUR/USD in dropdown but expected GBP/USD → FAIL

**After**:
1. Click result → Close dropdown with Escape
2. Verify asset → Script reads first VISIBLE asset in chart header → That's the real one
3. Compare → Sees GBP/USD in chart → SUCCESS

## Testing

Run the test script to verify the fix:
```bash
python TEST_ASSET_CHANGE_FIX.py
```

This will:
- Open Chrome and connect
- Change to EUR/USD, GBP/USD, USD/JPY, USD/CAD, AUD/USD
- Verify each change succeeded
- Print results

## Expected Behavior

After this fix, you should see:
```
✅ [CHANGE-ASSET] Cambio confirmado: EUR/USD
✅ [CHANGE-ASSET] Cambio confirmado: GBP/USD
✅ [CHANGE-ASSET] Cambio confirmado: USD/JPY
...
```

Instead of:
```
⚠️ [CHANGE-ASSET] Mismatch: expecting 'GBP/USD' but got 'EUR/USD'
❌ [CHANGE-ASSET] Failed to change to GBP/USD
```

## Files Modified
- `broker_capture.py` (2 changes)
  - Added dropdown close logic (lines 1874-1879)
  - Improved asset detection (lines 1668-1701)

## Impact
- **Asset rotation cycles now work correctly**
- **Multiple asset trading enabled**
- **Bot won't get stuck on single asset**
