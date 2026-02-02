# Asset Change - Improvements Applied 2025-12-30

## Issue
Asset selector was writing the search term correctly but the click wasn't working:
- ✅ Selector opens
- ✅ Search term written (e.g., "USD/JPY")
- ✅ Result "selected"
- ❌ Graph still shows old asset (e.g., "GBP/USD")

## Root Cause Analysis
Quotex requires **real browser clicks** that trigger proper DOM events. JavaScript `.click()` on elements found by the selector wasn't sufficient because:
1. Quotex may require specific event sequences (mousedown, mouseup, click)
2. The element found might not be the actual clickable button
3. Multiple identical text elements existed (in dropdown and elsewhere)

## Solutions Implemented

### 1. Exact Text Matching (Strategy 1)
**Lines 1848-1859**

- Look for **exact match** of full asset name (e.g., "USD/JPY")
- Use regex `^asset_name$` to avoid partial matches
- Apply `scroll_into_view_if_needed()` to ensure element is visible
- Use `click(force=True, timeout=3000)` for reliable Playwright clicks

```python
# Exact match gets highest priority
full_match = self.page.locator(f"button, div, li").filter(
    has_text=re.compile(f"^{re.escape(asset_name)}$", re.IGNORECASE)
)
if count > 0:
    await full_match.first.scroll_into_view_if_needed()
    await full_match.first.click(timeout=3000, force=True)
```

### 2. Partial Text Matching (Strategy 2)
**Lines 1861-1882**

- Fallback to partial match (e.g., find "USD" in dropdown list)
- Try multiple selector combinations
- Scroll into view before clicking

### 3. Smart JavaScript Fallback (Strategy 3)
**Lines 1885-1925**

Instead of simple DOM traversal, use **scoring algorithm**:
- **Exact match score: 100** → highest priority
- **Partial match score: 50** → lower priority
- Only click **visible elements** (offsetParent !== null, display !== 'none')
- Find best match by score before clicking

```javascript
// Exact match gets highest score
if (text === asset_full.toUpperCase()) {
    best_match = el;
    best_score = 100;
    break;
}
// Partial match gets medium score
else if (text.includes(asset_part)) {
    if (best_score < 50) {
        best_match = el;
        best_score = 50;
    }
}
```

### 4. Delay for Dropdown Reaction
**Lines 1933-1934**

Added **1.5 second delay** after click before pressing Escape:
- Gives Quotex time to react to the click
- Allows dropdown to update before closure
- Prevents race conditions

```python
logger.info("   [CHANGE-ASSET] [3.5/5] Waiting for dropdown auto-close...")
await asyncio.sleep(1.5)  # Give dropdown time to react to click
```

## Expected Behavior

**Before (Failing)**:
```
[CHANGE-ASSET] ✓ Resultado seleccionado
[CHANGE-ASSET] [5/5] Verificando...
✓ Asset detectado: GBP/USD  ← Still old asset!
⚠️ Mismatch: expecting 'USD/JPY' but got 'GBP/USD'
```

**After (Should Work)**:
```
[CHANGE-ASSET] ✓ Resultado seleccionado (exact match)
[CHANGE-ASSET] [3.5/5] Waiting for dropdown auto-close...
[CHANGE-ASSET] [4/5] Waiting for graph load...
[CHANGE-ASSET] [5/5] Verifying...
✓ Asset detectado: USD/JPY  ← NEW asset!
✅ [CHANGE-ASSET] Change confirmed: USD/JPY
```

## Key Changes

1. **More aggressive Playwright clicks**:
   - `click(force=True)` bypasses visibility checks
   - `timeout=3000` gives 3 seconds for click to register
   - `scroll_into_view_if_needed()` ensures element is visible

2. **Smarter element detection**:
   - Regex exact matching instead of contains
   - Scoring algorithm to find best match
   - Only clicks visible elements

3. **Timing improvements**:
   - 1.5s delay allows Quotex to process click
   - Escape key to ensure dropdown closes
   - 8s WebSocket wait remains for data sync

## Test
If this still doesn't work after running the bot, the issue might be:
1. **Element selector changed in Quotex** - needs DOM inspection
2. **Quotex requires double-click** - add sequential clicks
3. **Different event type required** - may need hover before click

In that case, we'd need to inspect the actual HTML structure in Chrome DevTools.

## Files Modified
- `broker_capture.py` (lines 1838-1944)
  - Improved result selection (exact match first)
  - Better JavaScript fallback with scoring
  - Added dropdown reaction time
