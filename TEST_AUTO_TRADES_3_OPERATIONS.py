"""
Test Script: Execute 3 Automatic Trades with Fixed Capital Management
=========================================================================

Este script verifica que el bot pueda ejecutar 3 operaciones automáticas:
1. Lee el capital de config.json (total_capital)
2. Calcula el 10% del capital para cada operación
3. Coloca trades automáticos con la lógica de place_trade
4. Verifica que se ejecutan correctamente

INSTRUCCIONES:
1. ABRE EL BROKER (Quotex o PocketOption) con Chrome en puerto 9222
2. Ten un activo visible (ej: GBP/USD)
3. Ejecuta este script: python TEST_AUTO_TRADES_3_OPERATIONS.py
4. El bot colocará 3 trades automáticos en modo AUTO

CAPITAL MANAGEMENT:
- Total Capital: $10,000 (de config.json)
- Capital per Trade (10%): $1,000
"""

import sys
import os
import json
import time
from datetime import datetime

# Add current directory to path
sys.path.insert(0, 'c:/Users/usuario/Documents/2')

from logger_config import setup_logger
from broker_capture import BrokerCapture
from trade_executor import TradeExecutor
from signal_generator import SignalGenerator
from phase1_integration import Phase1System
from operation_modes import OperationMode

logger = setup_logger(__name__)

def create_mock_signal(asset: str, direction: str, confidence: float = 0.75) -> dict:
    """Create a mock signal for testing."""
    return {
        'asset': asset,
        'direction': direction,
        'confidence': confidence,
        'expiration_minutes': 2,
        'position_size': 100.0,  # Will be overridden by TradeExecutor
        'entry_price': 1.33085,
        'category': 'TREND'
    }

def main():
    print("\n" + "="*80)
    print("🚀 TEST AUTO MODE: 3 AUTOMATIC TRADES WITH CAPITAL MANAGEMENT")
    print("="*80 + "\n")
    
    # Step 1: Load config
    print("[SETUP] Loading configuration...")
    try:
        with open('config.json', 'r') as f:
            config = json.load(f)
        total_capital = config.get('risk_management', {}).get('total_capital', 10000.0)
        print(f"✓ Config loaded. Total Capital: ${total_capital:.2f}")
    except Exception as e:
        print(f"✗ Error loading config: {e}")
        return
    
    # Step 2: Initialize broker
    print("\n[BROKER] Initializing broker connection...")
    try:
        broker = BrokerCapture(broker='quotex', use_existing=True)
        broker.start(headless=False)
        print("✓ Broker started (connecting to port 9222)")
        time.sleep(3)  # Wait for browser connection
    except Exception as e:
        print(f"✗ Error starting broker: {e}")
        return
    
    # Step 3: Set trading capital
    print("\n[CAPITAL] Setting trading capital...")
    try:
        broker.set_trading_capital(total_capital)
        capital_per_trade = total_capital * 0.10
        print(f"✓ Trading Capital: ${total_capital:.2f}")
        print(f"✓ Capital per Trade (10%): ${capital_per_trade:.2f}")
    except Exception as e:
        print(f"✗ Error setting capital: {e}")
        return
    
    # Step 4: Initialize TradeExecutor
    print("\n[EXECUTOR] Initializing trade executor...")
    try:
        executor = TradeExecutor(broker, config)
        executor.set_trading_capital(total_capital)
        print(f"✓ TradeExecutor initialized")
        print(f"✓ Position size per trade: ${executor.trading_capital * executor.capital_percent_per_trade:.2f}")
    except Exception as e:
        print(f"✗ Error initializing executor: {e}")
        return
    
    # Step 5: Execute 3 trades
    print("\n" + "="*80)
    print("⚡ EXECUTING 3 AUTOMATIC TRADES")
    print("="*80 + "\n")
    
    test_trades = [
        {
            'asset': 'GBP/USD',
            'direction': 'CALL',
            'confidence': 0.73,
            'description': 'Trade 1: CALL on GBP/USD (High Confidence)'
        },
        {
            'asset': 'GBP/USD',
            'direction': 'PUT',
            'confidence': 0.60,
            'description': 'Trade 2: PUT on GBP/USD (Medium Confidence)'
        },
        {
            'asset': 'GBP/USD',
            'direction': 'CALL',
            'confidence': 0.65,
            'description': 'Trade 3: CALL on GBP/USD (Medium-High Confidence)'
        }
    ]
    
    successful_trades = []
    failed_trades = []
    
    for idx, trade_info in enumerate(test_trades, 1):
        print(f"\n{'─'*80}")
        print(f"TRADE #{idx}: {trade_info['description']}")
        print(f"{'─'*80}")
        
        # Create signal
        signal = create_mock_signal(
            asset=trade_info['asset'],
            direction=trade_info['direction'],
            confidence=trade_info['confidence']
        )
        
        print(f"\n📊 Signal Details:")
        print(f"   Asset: {signal['asset']}")
        print(f"   Direction: {signal['direction']}")
        print(f"   Confidence: {signal['confidence']*100:.1f}%")
        print(f"   Expiration: {signal['expiration_minutes']} minutes")
        
        # Execute trade
        print(f"\n⏳ Executing trade...")
        try:
            success, trade_id = executor.execute_trade(signal)
            
            if success:
                print(f"\n✅ TRADE #{idx} EXECUTED SUCCESSFULLY!")
                print(f"   Trade ID: {trade_id}")
                print(f"   Amount: ${executor.trading_capital * executor.capital_percent_per_trade:.2f} (10% of capital)")
                successful_trades.append((idx, trade_id, signal['asset'], signal['direction']))
                
                # Wait before next trade
                if idx < len(test_trades):
                    print(f"\n⏳ Waiting 3 seconds before next trade...")
                    time.sleep(3)
            else:
                print(f"\n✗ TRADE #{idx} FAILED!")
                failed_trades.append((idx, signal['asset'], signal['direction']))
                
        except Exception as e:
            print(f"\n✗ ERROR executing trade #{idx}: {e}")
            failed_trades.append((idx, signal['asset'], signal['direction']))
    
    # Summary
    print("\n" + "="*80)
    print("📊 TEST SUMMARY")
    print("="*80 + "\n")
    
    print(f"Total Trades Executed: {executor.total_trades}")
    print(f"Successful: {len(successful_trades)}")
    print(f"Failed: {len(failed_trades)}")
    
    if successful_trades:
        print(f"\n✅ SUCCESSFUL TRADES:")
        for trade_num, trade_id, asset, direction in successful_trades:
            print(f"   #{trade_num}: {asset} {direction} (ID: {trade_id})")
    
    if failed_trades:
        print(f"\n✗ FAILED TRADES:")
        for trade_num, asset, direction in failed_trades:
            print(f"   #{trade_num}: {asset} {direction}")
    
    # Capital Summary
    print(f"\n💰 CAPITAL MANAGEMENT:")
    print(f"   Initial Capital: ${total_capital:.2f}")
    print(f"   Per-Trade Amount (10%): ${executor.trading_capital * executor.capital_percent_per_trade:.2f}")
    print(f"   Total Risked (if all succeed): ${(executor.trading_capital * executor.capital_percent_per_trade) * len(successful_trades):.2f}")
    
    print(f"\n" + "="*80)
    if len(successful_trades) >= 3:
        print("🎉 SUCCESS! All 3 trades executed automatically with proper capital management")
        print("✨ AUTO MODE is working correctly!")
    elif len(successful_trades) > 0:
        print(f"⚠️  PARTIAL SUCCESS: {len(successful_trades)} out of 3 trades executed")
        print("💡 Check the logs above for failed trade details")
    else:
        print("❌ NO TRADES EXECUTED - Check broker connection and try again")
        print("💡 Make sure:")
        print("   1. Chrome is running with --remote-debugging-port=9222")
        print("   2. A valid asset is displayed on the broker chart")
        print("   3. The CALL/PUT buttons are visible and clickable")
    print("="*80 + "\n")
    
    # Cleanup
    print("[CLEANUP] Closing broker connection...")
    try:
        broker.close()
        print("✓ Broker closed")
    except Exception as e:
        print(f"⚠️  Error closing broker: {e}")

if __name__ == "__main__":
    main()
