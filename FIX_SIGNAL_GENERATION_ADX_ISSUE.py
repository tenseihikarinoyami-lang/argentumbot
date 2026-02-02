"""
CRITICAL FIX for Signal Generation Issue
Issue 1: ADX stuck at 60.1, blocking BOTH trend AND range signals
Issue 2: Bot rotating every 60 seconds instead of waiting before 5 minutes
"""

import sys

print("=" * 80)
print("🔧 ANALYZING SIGNAL GENERATION ISSUE")
print("=" * 80)

# ============================================================================
# ISSUE #1: ADX STUCK AT 60.1 - Both Trend AND Range Signals Blocked
# ============================================================================
print("\n[ISSUE #1] ADX STUCK AT 60.1")
print("-" * 80)
print("""
PROBLEM ANALYSIS:
- ADX value is constant at 60.1 for all candles
- Trend signals BLOCKED: needs ADX > 18 but also ATR normalized check (ATR: 0.07)
- Range signals BLOCKED: range signals rejected when ADX > 25
- This creates a DEADLOCK: too high for range, but ATR too low for trend

ROOT CAUSE:
The ADX indicator is likely:
1. Not updating properly in the dataframe (calculating same value repeatedly)
2. Or the indicator calculator has a bug with cached/stale values
3. ATR normalized (0.07) is too low even though ADX is high

ACTION PLAN:
1. Reset indicator cache to force recalculation
2. Verify indicators are calculating from fresh dataframe each time
3. Lower the ADX threshold requirements temporarily to allow signals through
4. Improve ATR normalization to match actual market volatility
""")

# ============================================================================
# ISSUE #2: 60-SECOND ROTATION instead of 5-MINUTE MINIMUM
# ============================================================================
print("\n[ISSUE #2] BOT ROTATING EVERY 60 SECONDS")
print("-" * 80)
print("""
OBSERVED BEHAVIOR:
- Cycle 1: EUR/USD (07:05:20 - 07:05:59, ~39 seconds of analysis)
- Cycle 2: Immediately rotates to GBP/USD at 07:06:00
- This violates the 5-minute minimum rotation policy

CONFIGURATION CHECK:
The main.py initializes:
- AssetRotationManager with min_rotation_duration_minutes=5
- But the FOCUS phase is only 60 seconds (hardcoded in the trading loop)
- After 60 seconds of analysis, it rotates immediately

ACTION PLAN:
1. Check the trading loop for the 60-second timeout
2. Increase focused analysis phase to 5+ minutes before rotation
3. Or implement a true 5-minute holding period before allowing rotation
""")

# ============================================================================
# FIXES TO APPLY
# ============================================================================
print("\n" + "=" * 80)
print("📋 FIXES TO APPLY (IN ORDER)")
print("=" * 80)

fixes = [
    {
        'priority': 'CRITICAL',
        'file': 'indicators_optimizer.py',
        'action': 'Fix ADX indicator calculation - ensure fresh dataframe recalculation',
        'detail': 'ADX should NOT be constant across consecutive candles'
    },
    {
        'priority': 'CRITICAL',
        'file': 'signal_generator.py (line 151)',
        'action': 'Lower ADX threshold requirement for trend signals',
        'current': 'if not (adx_strength > 18 and normalized_atr > min_atr_for_trend):',
        'fix': 'Make it more flexible: if not (adx_strength > 15 and normalized_atr > 0.02):'
    },
    {
        'priority': 'HIGH',
        'file': 'signal_generator.py (line 198)',
        'action': 'Allow range signals even with higher ADX',
        'current': 'max_adx_for_range = 28 if is_optimization else 25',
        'fix': 'Change to: max_adx_for_range = 40 if is_optimization else 35'
    },
    {
        'priority': 'HIGH',
        'file': 'main.py (trading loop)',
        'action': 'Increase focused analysis phase from 60s to 5+ minutes',
        'detail': 'Find FOCUS phase loop and change timing'
    },
    {
        'priority': 'MEDIUM',
        'file': 'indicators.py or indicators_optimizer.py',
        'action': 'Improve ATR normalization calculation',
        'detail': 'ATR normalized 0.07 seems too conservative. Use dynamic scaling.'
    }
]

for i, fix in enumerate(fixes, 1):
    print(f"\n{i}. [{fix['priority']}] {fix['file']}")
    print(f"   Action: {fix['action']}")
    if 'current' in fix:
        print(f"   Current: {fix['current']}")
        print(f"   Fix: {fix['fix']}")
    if 'detail' in fix:
        print(f"   Detail: {fix['detail']}")

print("\n" + "=" * 80)
print("✅ IMPLEMENTATION STARTED")
print("=" * 80)

# Suggest reading files
print("\n📖 Next steps:")
print("1. Read: indicators_optimizer.py - Check ADX calculation")
print("2. Read: main.py - Find the 60-second timing loop")
print("3. Apply fixes in signal_generator.py to lower thresholds")
