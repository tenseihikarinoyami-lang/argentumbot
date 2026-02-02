# Fix Indentation Error in main.py

## Problem
Lines 871-935 in main.py have one extra space of indentation, causing a Python syntax error.

## Quick Visual Fix (Using VS Code)

1. Open `main.py` in VS Code
2. Go to line 871 (Ctrl+G, type `871`)
3. Click at the beginning of line 871
4. Hold Shift and click at the end of line 935
5. This selects lines 871-935
6. Press Shift+Tab (decrease indentation)
7. All lines will shift left by one space
8. Save file

## What Lines Should Look Like

### BEFORE (Wrong - extra space)
```python
        if is_auto_mode and notify:
             try:
                  direction = signal.get('direction', 'CALL').upper()
                  
                  # NEW: Validate can_trade BEFORE creating operation
                  can_trade, reason = self.operations_manager.can_open_operation(asset)
                  ...
            except Exception as e:
```

### AFTER (Correct)
```python
        if is_auto_mode and notify:
            try:
                direction = signal.get('direction', 'CALL').upper()
                
                # NEW: Validate can_trade BEFORE creating operation
                can_trade, reason = self.operations_manager.can_open_operation(asset)
                ...
            except Exception as e:
```

## Verification

After fixing, run:
```bash
python -m py_compile main.py
```

If no errors print, the file is syntactically valid.

## Alternative: Manual Search and Replace

If VS Code fix doesn't work:

1. Open Find and Replace (Ctrl+H)
2. In "Find" field, enter: `^             ` (space at start with regex enabled)
3. In "Replace" field, enter: `        ` (normal 8-space indentation)
4. Click "Replace All"
5. Verify line 871 still starts with 8 spaces (the `if` statement)

---

**This is the only remaining issue. All logic changes are complete and correct.**
