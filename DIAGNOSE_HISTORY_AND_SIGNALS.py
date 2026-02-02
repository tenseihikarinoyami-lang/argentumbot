#!/usr/bin/env python3
"""
Diagnostic script to verify:
1. History tracker is properly saving and retrieving trades
2. Signal generator produces balanced CALL/PUT signals
"""

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
import json

def check_history_database():
    """Check timeseries.db for trade data"""
    print("\n" + "="*70)
    print("📊 CHECKING HISTORY DATABASE (timeseries.db)")
    print("="*70)
    
    db_path = 'timeseries.db'
    if not Path(db_path).exists():
        print("❌ timeseries.db NOT FOUND")
        return False
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check trade_executions table
        cursor.execute("SELECT COUNT(*) FROM trade_executions")
        total_trades = cursor.fetchone()[0]
        print(f"✅ Total trades in DB: {total_trades}")
        
        # Get last 5 trades
        cursor.execute("""
            SELECT id, timestamp, asset, direction, entry_price, status, result
            FROM trade_executions
            ORDER BY timestamp DESC
            LIMIT 5
        """)
        
        print("\n📋 Last 5 trades:")
        for row in cursor.fetchall():
            trade_id, ts, asset, direction, price, status, result = row
            print(f"  ID={trade_id} | {ts} | {asset} | {direction} | ${price:.4f} | {status} | {result}")
        
        # Check breakdown by direction
        cursor.execute("""
            SELECT direction, COUNT(*) as count
            FROM trade_executions
            GROUP BY direction
        """)
        print("\n📈 Breakdown by direction:")
        call_count = 0
        put_count = 0
        for direction, count in cursor.fetchall():
            print(f"  {direction}: {count}")
            if direction == 'CALL':
                call_count = count
            elif direction == 'PUT':
                put_count = count
        
        if call_count > 0 and put_count > 0:
            ratio = call_count / put_count if put_count > 0 else float('inf')
            print(f"\n  CALL/PUT Ratio: {ratio:.2f}:1")
            if ratio > 2.0:
                print("  ⚠️  WARNING: Too many CALL signals vs PUT")
            elif ratio < 0.5:
                print("  ⚠️  WARNING: Too many PUT signals vs CALL")
            else:
                print("  ✅ Balanced signal generation")
        
        # Check for recent trades (last 24h)
        cursor.execute("""
            SELECT COUNT(*) FROM trade_executions
            WHERE timestamp > datetime('now', '-1 day')
        """)
        recent = cursor.fetchone()[0]
        print(f"\n✅ Trades in last 24 hours: {recent}")
        
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ Error checking database: {e}")
        return False

def check_signal_generation():
    """Check if signal generator produces balanced signals"""
    print("\n" + "="*70)
    print("🎯 TESTING SIGNAL GENERATION")
    print("="*70)
    
    try:
        from signal_generator import SignalGenerator
        from indicators import TechnicalIndicators
        import numpy as np
        
        # Create dummy indicators
        dummy_indicators = {
            'rsi': {'value': 45, 'signal': 'neutral'},
            'macd': {'histogram': 0.5, 'signal': 'bullish'},
            'stochastic': {'k': 40, 'd': 35, 'signal': 'neutral'},
            'bollinger': {'signal': 'neutral', 'price_position': 0.5},
            'ichimoku': {'trend': 'neutral'},
            'obv': {'trend': 'bullish'},
            'ema': {'values': {'ema_9': 100, 'ema_21': 99, 'ema_50': 98}},
            'atr': {'normalized_value': 1.2},
            'adx': {'value': 25},
            'close_price': 100,
            'high_price': 101,
            'low_price': 99
        }
        
        config = {
            'ml_settings': {'min_confidence': 0.70},
            'indicators': {'dynamic_expiration_atr_threshold': 1.5, 'atr_min_threshold_for_trend': 0.5}
        }
        
        generator = SignalGenerator(config)
        
        # Test multiple scenarios
        scenarios = [
            ("High RSI (Overbought)", {**dummy_indicators, 'rsi': {'value': 75, 'signal': 'overbought'}}),
            ("Low RSI (Oversold)", {**dummy_indicators, 'rsi': {'value': 25, 'signal': 'oversold'}}),
            ("Neutral RSI (50)", {**dummy_indicators, 'rsi': {'value': 50, 'signal': 'neutral'}}),
            ("Bullish Trend", {**dummy_indicators, 'rsi': {'value': 55}, 'macd': {'histogram': 1.5}, 'ema': {'values': {'ema_9': 102, 'ema_21': 100, 'ema_50': 98}}}),
            ("Bearish Trend", {**dummy_indicators, 'rsi': {'value': 45}, 'macd': {'histogram': -1.5}, 'ema': {'values': {'ema_9': 98, 'ema_21': 100, 'ema_50': 102}}}),
        ]
        
        call_count = 0
        put_count = 0
        
        for scenario_name, indicators in scenarios:
            trend, confirms = generator.get_strong_trend_direction(indicators, is_optimization=True)
            print(f"\n{scenario_name}:")
            print(f"  RSI: {indicators['rsi']['value']:.1f}")
            print(f"  Result: {trend} ({confirms} confirmations)")
            if trend == 'CALL':
                call_count += 1
            elif trend == 'PUT':
                put_count += 1
        
        print(f"\n📊 Signal Summary:")
        print(f"  CALL: {call_count}")
        print(f"  PUT: {put_count}")
        
        if call_count > 0 and put_count > 0:
            print("  ✅ Both CALL and PUT generated")
        elif call_count > 0:
            print("  ⚠️  Only CALL signals generated - PUT bias may exist")
        elif put_count > 0:
            print("  ⚠️  Only PUT signals generated")
        else:
            print("  ❌ No signals generated at all")
        
        return True
        
    except Exception as e:
        print(f"❌ Error testing signal generation: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    print("\n" + "="*70)
    print("🔍 TRADING BOT DIAGNOSTIC - HISTORY & SIGNAL GENERATION")
    print("="*70)
    
    history_ok = check_history_database()
    signal_ok = check_signal_generation()
    
    print("\n" + "="*70)
    print("📋 SUMMARY")
    print("="*70)
    print(f"History Database: {'✅ OK' if history_ok else '❌ FAILED'}")
    print(f"Signal Generation: {'✅ OK' if signal_ok else '❌ FAILED'}")
    
    print("\n💡 NEXT STEPS:")
    if not history_ok:
        print("  1. Make sure history_tracker is initialized in main.py")
        print("  2. Check that trades are being saved via history_tracker.save_trade_execution()")
        print("  3. Verify web_interface.py uses bot.history_tracker.get_trades_history()")
    
    if not signal_ok:
        print("  1. Review signal_generator.py PUT/CALL logic")
        print("  2. Check that PUT signals are prioritized (checked first)")
        print("  3. Monitor RSI values to ensure they vary above/below 50")

if __name__ == '__main__':
    main()
