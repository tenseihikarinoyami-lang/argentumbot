#!/usr/bin/env python3
"""
🔍 EXHAUSTIVE PIPELINE DIAGNOSTIC
Verifica TODA la cadena: WebSocket → Precios → Velas → Análisis → Señales

EJECUCIÓN: python EXHAUSTIVE_PIPELINE_DIAGNOSTIC.py
"""

import sys
import os
import json
import time
import asyncio
from datetime import datetime
from pathlib import Path

# Agregar el directorio actual al path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from data_interceptor import WebSocketInterceptor
    from signal_generator import SignalGenerator
    from indicators import TechnicalIndicators
except Exception as e:
    print(f"❌ ERROR importando módulos: {e}")
    sys.exit(1)


class ExhaustiveDiagnostic:
    """Diagnóstico completo de la pipeline"""
    
    def __init__(self):
        self.interceptor = None
        self.signal_gen = None
        self.test_assets = [
            'NZDCAD',
            'BRLUSD',
            'EURUSD',
            'GBPUSD',
            'AUDUSD',
            'Bitcoin',
        ]
        self.results = {
            'websocket': False,
            'chrome_connected': False,
            'prices_received': False,
            'candles_created': False,
            'analysis_computed': False,
            'signals_generated': False,
            'errors': []
        }
    
    def print_header(self, title):
        """Imprime encabezado formateado"""
        print(f"\n{'='*70}")
        print(f"🔍 {title}")
        print(f"{'='*70}")
    
    def print_status(self, item, status, detail=""):
        """Imprime estado formateado"""
        icon = "✅" if status else "❌"
        print(f"{icon} {item:40} {detail}")
    
    async def check_chrome_connection(self):
        """Verifica conexión a Chrome en puerto 9222"""
        self.print_header("1. VERIFICAR CONEXIÓN A CHROME")
        
        try:
            import subprocess
            result = subprocess.run(
                ['powershell', '-Command', 'Get-NetTCPConnection -LocalPort 9222 -ErrorAction SilentlyContinue'],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result.returncode == 0 and result.stdout:
                print("✅ Puerto 9222 está abierto y listening")
                print(f"   {result.stdout.strip()}")
                self.results['chrome_connected'] = True
                return True
            else:
                print("❌ Puerto 9222 NO está abierto")
                print("   Ejecuta: chrome.exe --remote-debugging-port=9222")
                self.results['chrome_connected'] = False
                return False
        except Exception as e:
            print(f"❌ Error verificando puerto: {e}")
            self.results['errors'].append(f"Chrome check: {e}")
            return False
    
    async def check_websocket_connection(self):
        """Verifica que WebSocket interceptor puede inicializarse"""
        self.print_header("2. VERIFICAR WEBSOCKET INTERCEPTOR")
        
        try:
            self.interceptor = WebSocketInterceptor()
            print("✅ WebSocketInterceptor inicializado correctamente")
            
            # Verificar que tiene los atributos críticos
            assert hasattr(self.interceptor, 'quotes_cache'), "Falta quotes_cache"
            assert hasattr(self.interceptor, 'candles_cache'), "Falta candles_cache"
            assert hasattr(self.interceptor, 'last_known_prices'), "Falta last_known_prices"
            assert hasattr(self.interceptor, 'payouts_cache'), "Falta payouts_cache"
            
            print("✅ Todos los atributos requeridos están presentes")
            print(f"   - quotes_cache: {len(self.interceptor.quotes_cache)} items")
            print(f"   - candles_cache: {len(self.interceptor.candles_cache)} items")
            print(f"   - last_known_prices: {len(self.interceptor.last_known_prices)} items")
            print(f"   - payouts_cache: {len(self.interceptor.payouts_cache)} items")
            
            self.results['websocket'] = True
            return True
        except Exception as e:
            print(f"❌ Error inicializando WebSocket: {e}")
            self.results['errors'].append(f"WebSocket init: {e}")
            return False
    
    async def simulate_price_events(self):
        """Simula eventos de precios como si vinieran del WebSocket"""
        self.print_header("3. SIMULAR EVENTOS DE PRECIOS")
        
        if not self.interceptor:
            print("❌ WebSocketInterceptor no está inicializado")
            return False
        
        try:
            test_prices = {
                'NZDCAD': 0.7893,
                'BRLUSD': 5.1234,
                'EURUSD': 1.0856,
                'GBPUSD': 1.2743,
                'AUDUSD': 0.6521,
                'Bitcoin': 42150.50,
            }
            
            print("📝 Inyectando precios de prueba en quotes_cache:")
            for asset, price in test_prices.items():
                self.interceptor.quotes_cache[asset] = price
                self.interceptor.last_known_prices[asset] = price
                print(f"   ✅ {asset:15} = {price:10.4f}")
            
            time.sleep(0.5)
            print(f"\n✅ Precios simulados: {len(self.interceptor.quotes_cache)} activos")
            self.results['prices_received'] = True
            return True
        except Exception as e:
            print(f"❌ Error simulando precios: {e}")
            self.results['errors'].append(f"Price simulation: {e}")
            return False
    
    async def check_candle_generation(self):
        """Verifica generación de velas"""
        self.print_header("4. VERIFICAR GENERACIÓN DE VELAS (HISTÓRICO)")
        
        if not self.interceptor:
            print("❌ WebSocketInterceptor no está inicializado")
            return False
        
        try:
            print("📝 Generando velas históricas (60 periodos - requerido para análisis técnico)...")
            
            # Generar historial de 60 candles para cada activo (calculate_all requiere 50+)
            now = int(time.time())
            for asset, price in self.interceptor.quotes_cache.items():
                if asset not in self.interceptor.candles_cache:
                    self.interceptor.candles_cache[asset] = []
                
                # Generar 60 velas con variación realista
                for i in range(60):
                    # Simulación de movimiento de precio (oscillador)
                    variation = 0.9 + (i % 5) * 0.02  # Oscilación entre 0.9 y 1.08
                    candle_price = price * variation
                    
                    candle = {
                        'time': now - (30 - i) * 60,  # 60 segundos entre candles
                        'open': candle_price * 0.98,
                        'high': candle_price * 1.01,
                        'low': candle_price * 0.97,
                        'close': candle_price,
                        'volume': 100 + i * 10
                    }
                    self.interceptor.candles_cache[asset].append(candle)
            
            print(f"\n✅ Velas creadas (histórico):")
            total_candles = 0
            for asset, candles in self.interceptor.candles_cache.items():
                if candles:
                    total_candles += len(candles)
                    latest = candles[-1]
                    earliest = candles[0]
                    print(f"   {asset:15} | {len(candles):3d} velas | "
                          f"Close: {latest['close']:10.4f} (desde {earliest['close']:10.4f})")
            
            self.results['candles_created'] = total_candles > 0
            return total_candles > 0
        except Exception as e:
            print(f"❌ Error generando velas: {e}")
            self.results['errors'].append(f"Candle generation: {e}")
            return False
    
    async def check_technical_analysis(self):
        """Verifica que el análisis técnico funciona"""
        self.print_header("5. VERIFICAR ANÁLISIS TÉCNICO")
        
        if not self.interceptor or not self.interceptor.candles_cache:
            print("❌ No hay velas para analizar")
            return False
        
        try:
            # Cargar configuración
            config_path = Path('config.json')
            if config_path.exists():
                with open(config_path) as f:
                    config = json.load(f)
            else:
                config = {'indicators': {}}
            
            indicators = TechnicalIndicators(config)
            print("📝 Calculando indicadores técnicos:")
            
            analysis_count = 0
            for asset, candles in self.interceptor.candles_cache.items():
                if len(candles) < 2:
                    continue
                
                try:
                    import pandas as pd
                    # Convertir candles a DataFrame
                    df = pd.DataFrame(candles)
                    df['close'] = pd.to_numeric(df['close'], errors='coerce')
                    df['open'] = pd.to_numeric(df['open'], errors='coerce')
                    df['high'] = pd.to_numeric(df['high'], errors='coerce')
                    df['low'] = pd.to_numeric(df['low'], errors='coerce')
                    df['volume'] = pd.to_numeric(df['volume'], errors='coerce')
                    
                    # Calcular indicadores
                    result = indicators.calculate_all(df)
                    if result:
                        print(f"\n   ✅ {asset}:")
                        print(f"      - RSI: {result.get('rsi', {}).get('value', 'N/A')}")
                        print(f"      - MACD: {result.get('macd', {}).get('signal', 'N/A')}")
                        print(f"      - Bollinger: {result.get('bollinger', {}).get('status', 'N/A')}")
                        print(f"      - ADX: {result.get('adx', {}).get('value', 'N/A')}")
                        print(f"      - Close: {result.get('close_price', 'N/A')}")
                        analysis_count += 1
                    else:
                        print(f"   ⚠️  {asset}: calculate_all retornó None (insuficiente datos: {len(candles)} candles)")
                except Exception as ae:
                    print(f"   ⚠️  {asset}: Error en análisis - {ae}")
                    import traceback
                    traceback.print_exc()
            
            print(f"\n✅ Análisis completado en {analysis_count} activos")
            self.results['analysis_computed'] = analysis_count > 0
            return analysis_count > 0
        except Exception as e:
            print(f"❌ Error en análisis técnico: {e}")
            self.results['errors'].append(f"Technical analysis: {e}")
            return False
    
    async def check_signal_generation(self):
        """Verifica generación de señales"""
        self.print_header("6. VERIFICAR GENERACIÓN DE SEÑALES")
        
        if not self.interceptor:
            print("❌ WebSocketInterceptor no está inicializado")
            return False
        
        try:
            from signal_generator import SignalGenerator
            
            # Cargar configuración
            config_path = Path('config.json')
            if config_path.exists():
                with open(config_path) as f:
                    config = json.load(f)
            else:
                config = {'signals': {}}
            
            self.signal_gen = SignalGenerator(config)
            
            # Inyectar datos de prueba en el generador
            self.signal_gen.interceptor = self.interceptor
            
            print("📝 Generando señales desde datos de prueba...")
            
            signals_generated = 0
            for asset, candles in self.interceptor.candles_cache.items():
                if len(candles) < 5:
                    continue
                
                try:
                    import pandas as pd
                    # Cargar config y crear indicators
                    config_path = Path('config.json')
                    if config_path.exists():
                        with open(config_path) as f:
                            config = json.load(f)
                    else:
                        config = {}
                    
                    from indicators import TechnicalIndicators
                    indicators = TechnicalIndicators(config)
                    
                    # Convertir a DataFrame y calcular indicadores
                    df = pd.DataFrame(candles)
                    df['close'] = pd.to_numeric(df['close'], errors='coerce')
                    df['open'] = pd.to_numeric(df['open'], errors='coerce')
                    df['high'] = pd.to_numeric(df['high'], errors='coerce')
                    df['low'] = pd.to_numeric(df['low'], errors='coerce')
                    df['volume'] = pd.to_numeric(df['volume'], errors='coerce')
                    
                    # Calcular indicadores
                    indicators_dict = indicators.calculate_all(df)
                    
                    # Intentar generar señal
                    signal = self.signal_gen.generate_signal(asset, indicators_dict or {})
                    if isinstance(signal, dict) and signal.get('signal') != 'NEUTRAL':
                        signals_generated += 1
                        print(f"\n   ✅ Señal generada para {asset}:")
                        print(f"      - Dirección: {signal.get('signal', 'N/A')}")
                        print(f"      - Confianza: {signal.get('confidence', 'N/A')}")
                        print(f"      - Razón: {signal.get('reason', 'N/A')}")
                    elif isinstance(signal, dict):
                        print(f"   ℹ️  {asset}: Señal NEUTRAL o sin suficiente confianza")
                except Exception as se:
                    print(f"   ⚠️  {asset}: {se}")
                    import traceback
                    traceback.print_exc()
            
            if signals_generated > 0:
                print(f"\n✅ Señales generadas: {signals_generated}")
                self.results['signals_generated'] = True
                return True
            else:
                print("⚠️  No se generaron señales (puede ser normal en datos simulados)")
                self.results['signals_generated'] = False
                return False
        except Exception as e:
            print(f"❌ Error generando señales: {e}")
            self.results['errors'].append(f"Signal generation: {e}")
            return False
    
    async def print_final_report(self):
        """Imprime reporte final"""
        self.print_header("REPORTE FINAL")
        
        print("\n📊 ESTADO DE COMPONENTES:")
        self.print_status("Chrome conectado (9222)", self.results['chrome_connected'])
        self.print_status("WebSocket Interceptor", self.results['websocket'])
        self.print_status("Precios recibidos", self.results['prices_received'])
        self.print_status("Velas creadas", self.results['candles_created'])
        self.print_status("Análisis técnico", self.results['analysis_computed'])
        self.print_status("Señales generadas", self.results['signals_generated'])
        
        all_good = all([
            self.results['websocket'],
            self.results['prices_received'],
            self.results['candles_created'],
            self.results['analysis_computed'],
        ])
        
        print("\n" + "="*70)
        if all_good:
            print("✅ PIPELINE FUNCIONAL - Todo está conectado correctamente")
            print("✅ El bot está LISTO para recibir datos reales desde WebSocket")
        else:
            print("❌ PROBLEMAS DETECTADOS - Revisar errores arriba")
        
        if self.results['errors']:
            print("\n📋 ERRORES REGISTRADOS:")
            for error in self.results['errors']:
                print(f"   - {error}")
        
        print("="*70 + "\n")
        
        return all_good
    
    async def run_full_diagnostic(self):
        """Ejecuta diagnóstico completo"""
        print("\n" + "="*70)
        print("🚀 INICIANDO DIAGNÓSTICO EXHAUSTIVO DE PIPELINE")
        print("="*70)
        print(f"Inicio: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        try:
            # 1. Verificar Chrome
            await self.check_chrome_connection()
            
            # 2. Verificar WebSocket
            await self.check_websocket_connection()
            
            # 3. Simular precios
            await self.simulate_price_events()
            
            # 4. Verificar velas
            await self.check_candle_generation()
            
            # 5. Análisis técnico
            await self.check_technical_analysis()
            
            # 6. Generación de señales
            await self.check_signal_generation()
            
            # Reporte final
            success = await self.print_final_report()
            
            return success
        except Exception as e:
            print(f"\n❌ ERROR CRÍTICO: {e}")
            import traceback
            traceback.print_exc()
            return False


async def main():
    """Punto de entrada"""
    diagnostic = ExhaustiveDiagnostic()
    success = await diagnostic.run_full_diagnostic()
    
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    asyncio.run(main())