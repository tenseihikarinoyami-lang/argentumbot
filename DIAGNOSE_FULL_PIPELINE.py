#!/usr/bin/env python3
"""
🔍 EXHAUSTIVE PIPELINE DIAGNOSTIC
Verifica cada paso del flujo de datos: WebSocket → Cache → Candles → Analysis → Signals
"""

import asyncio
import json
import logging
import sys
import time
from datetime import datetime
from pathlib import Path
from collections import defaultdict

# Setup logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('pipeline_diagnostic.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class PipelineDiagnostic:
    def __init__(self):
        self.ws_events = defaultdict(int)
        self.quotes_cache = {}
        self.candles_cache = {}
        self.last_check = time.time()
        
    def read_bot_output(self):
        """Leer el output.log del bot para rastrear datos"""
        log_file = Path('bot_output.log')
        if not log_file.exists():
            logger.error("❌ bot_output.log no encontrado")
            return
        
        logger.info("=" * 80)
        logger.info("🔍 PIPELINE DIAGNOSTIC - FULL FLOW CHECK")
        logger.info("=" * 80)
        
        try:
            with open(log_file, 'r', encoding='utf-8', errors='ignore') as f:
                lines = f.readlines()
            
            # Analizar últimas líneas para encontrar estado actual
            recent_lines = lines[-500:]  # Últimas 500 líneas
            
            self._check_websocket_events(recent_lines)
            self._check_quotes_cache(recent_lines)
            self._check_candles(recent_lines)
            self._check_analysis(recent_lines)
            self._check_signals(recent_lines)
            
            self._print_summary()
            
        except Exception as e:
            logger.error(f"❌ Error leyendo logs: {e}")
    
    def _check_websocket_events(self, lines):
        """Verificar si WebSocket está recibiendo eventos"""
        logger.info("\n" + "="*80)
        logger.info("1️⃣  WEBSOCKET EVENTS CHECK")
        logger.info("="*80)
        
        ws_detected = [l for l in lines if '[WS-DETECTED]' in l or '[WS-DEBUG]' in l]
        
        if ws_detected:
            logger.info(f"✅ WebSocket events DETECTED: {len(ws_detected)} eventos")
            
            # Mostrar últimos 5 eventos
            logger.info("\n📍 Últimos 5 eventos WebSocket:")
            for line in ws_detected[-5:]:
                logger.info(f"   {line.strip()}")
            
            # Contar eventos por tipo de asset
            assets_detected = defaultdict(int)
            for line in ws_detected:
                if 'Asset name event:' in line:
                    parts = line.split('Asset name event:')
                    if len(parts) > 1:
                        asset_part = parts[1].split(',')[0].strip()
                        assets_detected[asset_part] += 1
            
            logger.info(f"\n📊 Assets detectados en WebSocket:")
            for asset, count in sorted(assets_detected.items(), key=lambda x: x[1], reverse=True)[:10]:
                logger.info(f"   {asset}: {count} eventos")
        else:
            logger.error("❌ NO WebSocket events detected!")
    
    def _check_quotes_cache(self, lines):
        """Verificar si prices están llegando a quotes_cache"""
        logger.info("\n" + "="*80)
        logger.info("2️⃣  QUOTES CACHE CHECK")
        logger.info("="*80)
        
        price_updates = [l for l in lines if 'PRICE-UPDATE' in l or 'quotes_cache' in l or 'Got price from cache' in l]
        
        if price_updates:
            logger.info(f"✅ Price updates DETECTED: {len(price_updates)} actualizaciones")
            logger.info("\n📍 Últimas 5 actualizaciones de precio:")
            for line in price_updates[-5:]:
                logger.info(f"   {line.strip()}")
        else:
            logger.warning("⚠️  NO price updates found in quotes_cache!")
            logger.warning("   This suggests WebSocket prices are NOT being processed")
    
    def _check_candles(self, lines):
        """Verificar si candles están siendo creadas"""
        logger.info("\n" + "="*80)
        logger.info("3️⃣  CANDLES CHECK")
        logger.info("="*80)
        
        candle_creates = [l for l in lines if 'candle' in l.lower() and ('create' in l.lower() or 'added' in l.lower() or 'append' in l.lower())]
        
        if candle_creates:
            logger.info(f"✅ Candles CREATED: {len(candle_creates)} candles")
            logger.info("\n📍 Últimas 5 creaciones de velas:")
            for line in candle_creates[-5:]:
                logger.info(f"   {line.strip()}")
        else:
            logger.error("❌ NO candles being created!")
            logger.error("   Without candles, analysis CANNOT run")
    
    def _check_analysis(self, lines):
        """Verificar si análisis técnicos se están ejecutando"""
        logger.info("\n" + "="*80)
        logger.info("4️⃣  ANALYSIS CHECK")
        logger.info("="*80)
        
        analysis_runs = [l for l in lines if 'RSI' in l or 'MACD' in l or 'Bollinger' in l or 'analysis' in l.lower()]
        
        if analysis_runs:
            logger.info(f"✅ Analysis RUNNING: {len(analysis_runs)} análisis")
            logger.info("\n📍 Últimos 5 análisis técnicos:")
            for line in analysis_runs[-5:]:
                logger.info(f"   {line.strip()}")
        else:
            logger.error("❌ NO technical analysis running!")
            logger.error("   This means candles are not being processed by analysis engine")
    
    def _check_signals(self, lines):
        """Verificar si señales se generan"""
        logger.info("\n" + "="*80)
        logger.info("5️⃣  SIGNALS CHECK")
        logger.info("="*80)
        
        signals = [l for l in lines if 'Signal' in l or 'signal' in l.lower()]
        strong_signals = [l for l in signals if 'STRONG' in l.upper() or 'BUY' in l.upper() or '⬆️' in l or '⬇️' in l]
        
        if strong_signals:
            logger.info(f"✅ SIGNALS GENERATED: {len(strong_signals)} señales")
            logger.info("\n📍 Últimas 5 señales:")
            for line in strong_signals[-5:]:
                logger.info(f"   {line.strip()}")
        else:
            logger.error("❌ NO signals being generated!")
            if signals:
                logger.info(f"   (Found {len(signals)} signal-related lines but no strong signals)")
    
    def _print_summary(self):
        """Imprimir resumen ejecutivo"""
        logger.info("\n" + "="*80)
        logger.info("📋 PIPELINE SUMMARY")
        logger.info("="*80)
        
        logger.info("""
EXPECTED FLOW:
  WebSocket Event → Normalize Asset → Update Cache → Create Candle → Run Analysis → Generate Signal
  
CURRENT STATUS:
  1. WebSocket Events: ✓ or ✗ (see above)
  2. Quotes Cache:      ✓ or ✗ (see above)
  3. Candles Created:   ✓ or ✗ (see above)
  4. Analysis Running:  ✓ or ✗ (see above)
  5. Signals Generated: ✓ or ✗ (see above)

IF ANY STEP IS ✗, THE PIPELINE BREAKS AT THAT POINT.
        """)
    
    async def real_time_monitor(self):
        """Monitor en tiempo real el pipeline"""
        logger.info("\n" + "="*80)
        logger.info("📡 REAL-TIME MONITORING (press Ctrl+C to stop)")
        logger.info("="*80)
        
        try:
            while True:
                self.read_bot_output()
                logger.info("\n⏳ Checking again in 5 seconds...")
                await asyncio.sleep(5)
        except KeyboardInterrupt:
            logger.info("\n✅ Diagnostic stopped by user")

def main():
    diag = PipelineDiagnostic()
    
    if len(sys.argv) > 1 and sys.argv[1] == '--monitor':
        # Real-time monitoring mode
        asyncio.run(diag.real_time_monitor())
    else:
        # Single check
        diag.read_bot_output()

if __name__ == '__main__':
    main()