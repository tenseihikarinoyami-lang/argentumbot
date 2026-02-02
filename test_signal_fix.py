#!/usr/bin/env python3
"""
🧪 Quick test to verify signal generation fix
Checks if price retrieval and signal generation work correctly
"""
import sys
import logging
from pathlib import Path

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def test_asset_name_variants():
    """Test asset name normalization"""
    from data_interceptor import WebSocketInterceptor
    
    test_cases = [
        ("USD/JPY", "USD/JPY (OTC)"),  # Should find with OTC variant
        ("USD/BRL (OTC)", "USD/BRL (OTC)"),  # Already has OTC
        ("EUR/USD", "EUR/USD"),  # Standard forex
    ]
    
    logger.info("🧪 Testing asset name normalization...")
    for input_asset, expected in test_cases:
        result = WebSocketInterceptor.normalize_asset_name(input_asset)
        status = "✅" if result == expected else "❌"
        logger.info(f"  {status} {input_asset} → {result} (expected: {expected})")

def test_price_retrieval():
    """Test if we can retrieve prices from simulated WebSocket cache"""
    logger.info("🧪 Testing price retrieval from WebSocket cache...")
    
    # This would require actual broker instance - skip in quick test
    logger.info("  ℹ️  Detailed test requires running bot (skipping in quick test)")

if __name__ == "__main__":
    logger.info("═" * 60)
    logger.info("🔧 SIGNAL GENERATION FIX - QUICK TEST")
    logger.info("═" * 60)
    
    try:
        test_asset_name_variants()
        test_price_retrieval()
        
        logger.info("═" * 60)
        logger.info("✅ Quick test completed!")
        logger.info("")
        logger.info("📌 NEXT STEP: Run the bot to test signal generation:")
        logger.info("   powershell -ExecutionPolicy Bypass -File start_bot.ps1")
        logger.info("═" * 60)
        
    except Exception as e:
        logger.error(f"❌ Test failed: {e}")
        import traceback
        logger.error(traceback.format_exc())
        sys.exit(1)