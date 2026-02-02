"""
Test script to verify asset change fix
Run: python TEST_ASSET_CHANGE_FIX.py
"""
import asyncio
import time
from broker_capture import BrokerCapture
from logger_config import setup_logger

logger = setup_logger(__name__)

async def test_asset_change():
    """Test changing assets sequentially"""
    
    print("\n" + "="*80)
    print("[TEST] ASSET CHANGE FIX - Sequential rotation test")
    print("="*80)
    
    broker = BrokerCapture(broker='quotex', use_existing=True)
    print("\n[1/4] Starting broker...")
    broker.start(headless=False)
    time.sleep(5)
    
    assets_to_test = ['EUR/USD', 'GBP/USD', 'USD/JPY', 'USD/CAD', 'AUD/USD']
    
    for i, asset in enumerate(assets_to_test, 1):
        print(f"\n[TEST {i}/5] Changing to: {asset}")
        print("-" * 60)
        
        success = await broker._change_asset_on_chart_async(asset)
        
        if success:
            print(f"✅ [SUCCESS] Asset changed to {asset}")
            current = await broker._get_current_chart_asset_async()
            print(f"   Verification: {current}")
        else:
            print(f"❌ [FAILED] Could not change to {asset}")
        
        time.sleep(2)
    
    print("\n" + "="*80)
    print("[TEST] Completed")
    print("="*80)
    
    broker.close()

if __name__ == '__main__':
    asyncio.run(test_asset_change())
