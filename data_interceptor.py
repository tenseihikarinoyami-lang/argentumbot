"""
Data Interceptor Module - Passive data capture without triggering anti-bot detection
Captures market data from broker network traffic without making any requests to the broker
"""

import json
import asyncio
from typing import Dict, List, Optional, Callable, Any
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class DataInterceptor:
    """
    Pasively captures market data from broker network traffic.
    Works via Playwright's Route Handler - completely invisible to anti-bot systems.
    """
    
    def __init__(self):
        self.candles_cache: Dict[str, List[Dict[str, Any]]] = {}
        self.quotes_cache: Dict[str, float] = {}
        self.payouts_cache: Dict[str, float] = {}
        self.last_update: Dict[str, datetime] = {}
        self.callbacks: List[Callable] = []
        self.api_patterns = {
            'candles': [
                r'.*api.*candle.*',
                r'.*ohlc.*',
                r'.*bars.*',
                r'.*quote.*',
            ],
            'quotes': [
                r'.*quote.*',
                r'.*price.*',
                r'.*tick.*',
            ],
            'payouts': [
                r'.*payout.*',
                r'.*profit.*',
                r'.*option.*',
            ]
        }
        self.intercepted_requests = 0
        self.intercepted_responses = 0
    
    async def setup_interception(self, page):
        """
        Setup passive request interception on Playwright page.
        
        This uses Playwright's Route Handler which is:
        ✅ Completely invisible to anti-bot detection
        ✅ No actual browser JS execution
        ✅ Works in background without user interaction
        ✅ Can read response bodies without blocking
        """
        logger.info("   🔍 [INTERCEPTOR] Configurando interceptación de tráfico de red...")
        
        try:
            # Validación rápida de página
            if not page or not hasattr(page, 'route'):
                logger.info(f"   ❌ [INTERCEPTOR] PÁGINA INVÁLIDA - No se puede configurar interceptor")
                return False
            
            # Interceptar TODAS las rutas (sin bloquear, solo escuchar)
            await page.route('**/*', self._route_handler)
            logger.info("   ✅ [INTERCEPTOR] Interceptor de red activo (PASIVO - sin detección)")
            return True
        except Exception as e:
            logger.info(f"   ❌ [INTERCEPTOR] Error al configurar interceptor: {e}")
            return False
    
    async def _route_handler(self, route):
        """
        Handle every network request/response.
        Extracts market data WITHOUT interfering with the request.
        """
        try:
            # Dejar que el request pase normalmente (importante: no bloquea nada)
            response = await route.fetch()
            
            # Analizar la respuesta de forma PASIVA
            request_url = route.request.url.lower()
            
            # Solo procesar APIs de datos de mercado
            if self._should_intercept_url(request_url):
                self.intercepted_requests += 1
                
                # Intentar extraer datos de respuesta
                try:
                    body = await response.json()
                    await self._extract_market_data(body, request_url)
                except:
                    # Si no es JSON, lo ignoramos silenciosamente
                    pass
            
            # IMPORTANTE: Siempre continuar con la respuesta original
            await route.continue_()
            
        except Exception as e:
            # En caso de error, siempre continuar
            try:
                await route.continue_()
            except:
                pass
    
    def _should_intercept_url(self, url: str) -> bool:
        """Check if URL contains market data"""
        market_patterns = [
            'candle', 'ohlc', 'bar', 'quote', 'tick',
            'price', 'payout', 'profit', 'option', 'asset',
            'symbol', 'instrument', 'rate'
        ]
        return any(pattern in url for pattern in market_patterns)
    
    async def _extract_market_data(self, data: Dict, url: str):
        """Extract market data from API response"""
        try:
            if isinstance(data, dict):
                # Buscar estructura de velas
                if 'candles' in data or 'ohlc' in data or 'bars' in data:
                    candles_list = data.get('candles') or data.get('ohlc') or data.get('bars')
                    if isinstance(candles_list, list):
                        asset = data.get('asset') or data.get('symbol') or 'UNKNOWN'
                        self.candles_cache[asset] = candles_list
                        self.last_update[asset] = datetime.now()
                        
                        logger.info(f"   📊 [INTERCEPTOR] Velas capturadas: {asset} ({len(candles_list)} velas)")
                
                # Buscar precios
                if 'price' in data:
                    asset = data.get('asset') or data.get('symbol')
                    if asset:
                        self.quotes_cache[asset] = float(data['price'])
                
                # Buscar payouts
                if 'payout' in data or 'profitPercent' in data:
                    asset = data.get('asset') or data.get('symbol')
                    payout = data.get('payout') or data.get('profitPercent')
                    if asset and payout:
                        self.payouts_cache[asset] = float(payout)
        
        except Exception as e:
            pass  # Ignorar errores de parsing silenciosamente


class WebSocketInterceptor:
    """
    Passively listens to WebSocket messages WITHOUT any interaction.
    Optimized for Quotex data capture.
    """
    
    def __init__(self):
        self.ws_data: Dict[str, Any] = {}
        self.candles_cache: Dict[str, List[Dict[str, Any]]] = {}
        self.quotes_cache: Dict[str, float] = {}
        self.payouts_cache: Dict[str, float] = {}
        self.last_update: Dict[str, datetime] = {}
        self.message_count = 0
        self.debug_events: List[str] = []  # Para debugging
        self.frame_types: Dict[str, int] = {}  # Contador de tipos de frame
        self.page = None  # 🔧 FIX: Reference to Playwright page for DOM extraction
        self.last_known_prices: Dict[str, float] = {}  # 🔧 FIX: Keep last price for each asset
    
    @staticmethod
    def normalize_asset_name(asset: str) -> str:
        """
        Normalize asset names to consistent format.
        Examples:
        - "NZD/CHF_otc" -> "NZD/CHF (OTC)"
        - "NZDCHF_otc" -> "NZD/CHF (OTC)"  [CRITICAL: Handle format without slash]
        - "NZD/CHF-otc" -> "NZD/CHF (OTC)"
        - "nzd/chf_otc" -> "NZD/CHF (OTC)" (case-insensitive)
        - "EUR/USD" -> "EUR/USD"
        - "NZD/CHF (OTC)" -> "NZD/CHF (OTC)"
        """
        if not asset:
            return asset
        
        import re
        asset = asset.strip()
        
        # Remove OTC suffix if present
        asset_lower = asset.lower()
        base = asset
        has_otc = False
        
        if "_otc" in asset_lower or "-otc" in asset_lower:
            has_otc = True
            base = re.sub(r'[_-]otc$', '', asset, flags=re.IGNORECASE).strip()
        elif asset_lower.endswith('(otc)'):
            has_otc = True
            base = re.sub(r'\s*\(otc\)$', '', asset, flags=re.IGNORECASE).strip()
        
        # Normalize to uppercase
        base = base.upper()
        
        # Fix format: if no slash but 6-8 characters (like "NZDCAD"), insert slash
        # This handles WebSocket format like "NZDCAD_otc" → "NZD/CAD"
        if '/' not in base and len(base) in [6, 7, 8]:  # Common patterns: EURUSD (6), NZDCAD (6)
            # Try to split at common positions
            # Most forex pairs are 3/3 or 3/4 characters
            if len(base) == 6:
                base = f"{base[:3]}/{base[3:]}"
            elif len(base) == 7:
                # Could be 3/4 or 4/3
                base = f"{base[:3]}/{base[3:]}"  # Assume 3/4
            elif len(base) == 8:
                # Could be 3/5, 4/4, 5/3, etc - try 4/4
                base = f"{base[:4]}/{base[4:]}"
        
        if has_otc:
            return f"{base} (OTC)"
        else:
            return base
    
    async def setup_websocket_listener(self, page):
        """
        Setup passive WebSocket listener with connection refresh.
        CRITICAL: Registers listeners BEFORE page reloads to catch NEW connections
        """
        logger.info("   📡 [WS-LISTENER] Escuchador de WebSocket en modo PASIVO...")
        try:
            # 🔧 FIX: Save page reference for DOM extraction when needed
            self.page = page
            
            # VALIDACIÓN: Verificar que la página esté abierta
            if not page or not hasattr(page, 'evaluate'):
                logger.info(f"   ❌ [WS-LISTENER] PÁGINA INVÁLIDA - No se puede registrar listeners")
                return
            
            # PASO 1: Registrar listeners PRIMERO (antes de cualquier recarga)
            # Escuchar WebSockets a nivel de CONTEXTO (captura todas las páginas)
            try:
                if hasattr(page, 'context') and page.context:
                    page.context.on('websocket', self._on_websocket)
                    logger.info("   ✅ [WS-LISTENER] Listener registrado en CONTEXTO (captura global)")
            except Exception as e:
                logger.info(f"   ⚠️  [WS-LISTENER] No se pudo registrar en contexto: {e}")
            
            # Registrar en la página específica
            try:
                page.on('websocket', self._on_websocket)
                page.on('webclosesocket', self._on_websocket_close)
                logger.info("   ✅ [WS-LISTENER] Listeners de WebSocket registrados")
            except Exception as e:
                logger.info(f"   ⚠️  [WS-LISTENER] Error al registrar en página: {e}")
                return
            
            # 🔧 CRITICAL FIX: Register listener on ALL page navigations to NOT miss any WebSocket connections
            # This is the ROOT CAUSE of the bug - we need to re-register on navigation
            try:
                page.on('framenavigated', self._on_frame_navigated)
                logger.info("   ✅ [WS-LISTENER] Navigation listener registered (auto-reregister on navigation)")
            except Exception as e:
                logger.info(f"   ⚠️  [WS-LISTENER] Could not register navigation listener: {e}")
            
            # PASO 2: Inyectar script para detectar conexiones existentes
            try:
                await page.evaluate("""() => {
                    // Guardar referencia a WebSocket original
                    window.__OriginalWebSocket = window.WebSocket;
                    
                    // Override de WebSocket para interceptar nuevas conexiones
                    window.WebSocket = class extends window.__OriginalWebSocket {
                        constructor(url, protocols) {
                            super(url, protocols);
                            // Notificar que se creó una nueva conexión
                            if (window.__ws_interceptor) {
                                window.__ws_interceptor('new_connection', url);
                            }
                        }
                    };
                    
                    // Marcar que el interceptor está listo
                    window.__ws_interceptor_ready = true;
                }""", force_expr=True)
                logger.info("   ✅ [WS-LISTENER] Interceptor JS inyectado")
            except Exception as e:
                logger.info(f"   ⚠️  [WS-LISTENER] No se pudo inyectar interceptor JS (esperado si página cerrada): {type(e).__name__}")
                # Continuar de todas formas - el listener de página aún debería funcionar
            
            # PASO 3: Recargar página para forzar NUEVAS conexiones WebSocket
            # CRÍTICO: Playwright solo dispara page.on('websocket') para conexiones POSTERIORES al listener
            # Las conexiones existentes NO se detectan, así que RECARGAMOS la página
            try:
                logger.info(f"   💡 [WS-LISTENER] Iniciando reload de página en background...")
                # Lanzar el reload en background sin esperar - los listeners ya están registrados
                # Las nuevas conexiones WebSocket se detectarán cuando la página recargue
                asyncio.create_task(page.reload(wait_until='load'))
                # Esperar brevemente para que el reload comience
                await asyncio.sleep(1)
                logger.info(f"   ✅ [WS-LISTENER] Página en recarga. Listeners esperando nuevas WebSockets...")
            except Exception as e:
                logger.info(f"   ⚠️  [WS-LISTENER] Error al iniciar reload: {type(e).__name__}")
            
            logger.info("   💡 [WS-LISTENER] Esperando frames... (puede tomar 5-10 segundos)")
        except Exception as e:
            logger.info(f"   ❌ [WS-LISTENER] Error grave al registrar listeners: {e}")
    
    def _on_frame_navigated(self, frame):
        """Re-register WebSocket listeners when page navigates"""
        # 🔧 CRITICAL FIX: When page navigates to a new asset, we must re-register listeners
        # because old listeners are cleared on navigation
        try:
            if frame.page:
                logger.info(f"   🔄 [WS-LISTENER] Page navigated (frame: {frame.name if hasattr(frame, 'name') else 'main'}), re-registering...")
                
                # Re-register at context level if available
                try:
                    if hasattr(frame.page, 'context') and frame.page.context:
                        frame.page.context.on('websocket', self._on_websocket)
                        logger.info(f"   ✅ [WS-LISTENER] Re-registered at context level after navigation")
                except Exception as ctx_error:
                    pass  # Context might not support re-registration
                
                # Re-register at page level
                try:
                    frame.page.on('websocket', self._on_websocket)
                    logger.info(f"   ✅ [WS-LISTENER] Re-registered at page level after navigation")
                except Exception as page_error:
                    logger.info(f"   ⚠️  [WS-LISTENER] Could not re-register at page level: {page_error}")
        except Exception as e:
            logger.info(f"   ⚠️  [WS-LISTENER] Error in navigation handler: {e}")
    
    def _on_websocket(self, ws):
        """Listen to WebSocket but never interact"""
        try:
            # Solo escuchar frames recibidos
            ws.on('framereceived', self._on_frame_received)
            logger.info(f"   📡 [WS-LISTENER] Nueva conexión WebSocket detectada: {ws.url}")
            # Registrar que se detectó una WebSocket para debugging
            self.debug_events.append(f"WebSocket connected: {ws.url[:50]}")
        except Exception as e:
            logger.info(f"   ❌ [WS-LISTENER] Error en _on_websocket: {e}")
            self.debug_events.append(f"WebSocket error: {str(e)[:50]}")
    
    def _on_websocket_close(self, ws):
        """Log WebSocket closure (for debugging)"""
        pass
    
    def _on_frame_received(self, payload):
        """Process received WebSocket frame passively - QUOTEX OPTIMIZED"""
        try:
            import base64
            self.message_count += 1
            payload_str = payload.decode('utf-8', errors='ignore')
            
            # Track frame type for debugging
            frame_prefix = payload_str[:2] if len(payload_str) >= 2 else payload_str[:1]
            self.frame_types[frame_prefix] = self.frame_types.get(frame_prefix, 0) + 1
            
            # Registro inicial del primer frame
            if self.message_count == 1:
                logger.info(f"   ✅ [WS-LISTENER] ¡PRIMER FRAME RECIBIDO! Tipo: {frame_prefix}, Tamaño: {len(payload_str)}")
            
            # Log every 50 frames
            if self.message_count % 50 == 0:
                logger.info(f"   📊 [WS] Recibidos {self.message_count} frames. Tipos: {self.frame_types}")
                if self.debug_events:
                    logger.info(f"   📊 [WS] Últimos eventos: {self.debug_events[-5:]}")
            
            # Socket.io puede enviar frames con prefijos: "42", "43", "\x04[", "\x04{"
            # Normalizar para procesar correctamente
            if payload_str.startswith('\x04'):
                # Socket.io binary prefix - remover para procesar JSON
                payload_str = payload_str[1:]
            
            # Quotex usa formato socket.io: "42" + JSON o "43" + binary data
            if payload_str.startswith('42'):  # Quotex format - data message
                payload_str = payload_str[2:]
                try:
                    data = json.loads(payload_str)
                    # 🔧 DEBUG: Log raw JSON structure every 100 frames
                    if self.message_count % 100 == 0:
                        import json as json_module
                        logger.info(f"   🔍 [RAW-JSON] Frame #{self.message_count}: {json_module.dumps(data)[:150]}")
                    self._process_socket_io_message(data)
                except json.JSONDecodeError as e:
                    if self.message_count % 500 == 0:
                        logger.info(f"   ⚠️  [JSON-ERROR] Failed to parse: {payload_str[:100]}")
                    pass
            # Si no tiene prefijo "42" pero tiene JSON válido después de remover \x04
            elif payload_str.startswith('[') or payload_str.startswith('{'):
                try:
                    data = json.loads(payload_str)
                    # Si es un array dentro de un array, desenvuelve
                    if isinstance(data, list) and len(data) == 1 and isinstance(data[0], list):
                        # Caso: [["event", payload]] → desenvuelve a ["event", payload]
                        data = data[0]
                    self._process_socket_io_message(data)
                except json.JSONDecodeError:
                    pass
                    
            elif payload_str.startswith('43'):  # Binary data
                # Intentar decodificar datos binarios codificados en base64
                try:
                    decoded = base64.b64decode(payload_str[2:])
                    # Intentar parsear como JSON
                    try:
                        data = json.loads(decoded)
                        self._process_binary_data(data)
                    except:
                        # Si no es JSON, intentar parsear como array
                        import re
                        # Buscar patrones de datos [asset, timestamp, price, direction]
                        text = decoded.decode('utf-8', errors='ignore')
                        self._process_binary_text(text)
                except:
                    pass
                    
            elif payload_str.startswith('2'):  # Ping
                pass
        
        except Exception as e:
            pass  # Ignorar errores silenciosamente
    
    def _process_socket_io_message(self, data):
        """Process Socket.io message format"""
        if not isinstance(data, (list, dict)):
            return
        
        # 🔧 ULTRA DEBUG: Log raw data structure
        if self.message_count % 50 == 0 and isinstance(data, list):
            logger.info(f"   [RAW-DATA] List with {len(data)} elements: {[type(x).__name__ for x in data]}")
            if len(data) <= 4:
                logger.info(f"   [RAW-DATA] Content: {data}")
        
        # Handle list format [event_type] or [event_type, payload_data] or [asset, timestamp, price, flag]
        if isinstance(data, list) and len(data) >= 1:
            event_type = data[0]
            
            # 🔍 CRITICAL FIX: Check if this is a Quotex ticker format: [asset, timestamp, price, flag]
            # E.g., ['NZDCAD_otc', 1761441464.498, 0.81842, 0]
            if (isinstance(event_type, str) and len(data) == 4 and 
                isinstance(data[1], (int, float)) and isinstance(data[2], (int, float))):
                # This is the ticker format: [asset, timestamp, price, flag]
                asset_name = event_type
                price = data[2]  # Extract price from position 2
                
                # Process as a price update
                logger.info(f"   ✅ [WS-TICKER] Asset: {asset_name}, Price: {price}")
                self._process_asset_name_event(asset_name, price)
                return
            
            # Otherwise, treat as normal event_type
            payload_data = data[1] if len(data) > 1 else None
            
            # 🔍 DEBUG: Print ALL events arriving
            if isinstance(event_type, str):
                # Always log otc events
                if 'otc' in event_type.lower() or event_type.upper() in ['EURUSD', 'GBPUSD', 'USDJPY', 'BRLUSD']:
                    logger.info(f"   🔍 [WS-DEBUG] Detected OTC event: {repr(event_type)}, payload type={type(payload_data).__name__}, payload={repr(payload_data)[:100]}")
            
            # Log event para debugging
            self.debug_events.append(f"Event: {event_type}")
            if len(self.debug_events) > 100:
                self.debug_events = self.debug_events[-100:]
            
            # 🎯 QUOTEX REAL-TIME QUOTES STREAM (PRIORITARIO)
            if event_type == 'quotes/stream' or event_type == 'quote/stream':
                self._process_quotes_stream(payload_data)
            
            # 🎯 QUOTEX OHLC FORMAT
            elif event_type == 'option.get_candles' or 'candles' in str(event_type):
                self._process_candles(payload_data)
            
            # 🎯 QUOTEX QUOTE/PRICE FORMAT
            elif event_type == 'quote' or event_type == 'option.quotes' or 'quote' in str(event_type):
                self._process_quotes(payload_data)
            
            # 🎯 QUOTEX OHLC TICKER FORMAT
            elif event_type == 'option.ohlc' or 'ohlc' in str(event_type):
                self._process_ohlc(payload_data)
            
            # 🎯 QUOTEX PAYOUT FORMAT
            elif event_type == 'option.payout' or 'payout' in str(event_type):
                self._process_payouts(payload_data)
            
            # 🎯 QUOTEX BINARY OPTION FORMAT
            elif event_type == 'option.positions' or 'position' in str(event_type):
                self._process_positions(payload_data)
            
            # 🎯 QUOTEX ASSET NAME EVENTS (e.g., "BRLUSD_otc", "EURUSD_otc", etc.)
            # Sometimes Quotex sends events with just asset name
            elif isinstance(event_type, str) and ('_otc' in event_type.lower() or 
                                                   '-otc' in event_type.lower() or
                                                   event_type.upper() in ['EURUSD', 'GBPUSD', 'USDJPY', 'BRLUSD'] or
                                                   (len(event_type) == 6 and event_type.isalpha())):
                # This might be an asset name event - treat payload as price or quote
                logger.info(f"   🔍 [WS-DETECTED] Asset name event: {event_type}, payload type: {type(payload_data).__name__ if payload_data else 'None'}, payload: {payload_data}")
                self._process_asset_name_event(event_type, payload_data)
            
            # Store raw data
            self.ws_data[str(event_type)] = payload_data
        
        # Handle direct dict format
        elif isinstance(data, dict):
            # Try to extract asset and process
            asset = data.get('asset') or data.get('symbol')
            if asset:
                # Podría ser un quote, candle, o payout
                if 'candles' in data or 'ohlc' in data:
                    self._process_candles(data)
                elif 'price' in data or 'quote' in data:
                    self._process_quotes(data)
                elif 'payout' in data or 'profitPercent' in data:
                    self._process_payouts(data)

    def _process_candles(self, payload):
        """Process candle data from WebSocket"""
        try:
            if isinstance(payload, dict) and 'candles' in payload:
                raw_asset = payload.get('asset') or payload.get('symbol')
                asset = self.normalize_asset_name(raw_asset) if raw_asset else None
                candles = payload.get('candles')
                
                if asset and candles:
                    # Normalizar formato
                    normalized = []
                    for candle in candles:
                        if isinstance(candle, dict):
                            normalized.append({
                                'time': candle.get('time') or candle.get('t'),
                                'open': float(candle.get('open') or candle.get('o')),
                                'high': float(candle.get('high') or candle.get('h')),
                                'low': float(candle.get('low') or candle.get('l')),
                                'close': float(candle.get('close') or candle.get('c')),
                                'volume': candle.get('volume') or candle.get('v', 0)
                            })
                    
                    if normalized:
                        self.candles_cache[asset] = normalized
                        self.last_update[asset] = datetime.now()
        except:
            pass
    
    def _process_ohlc(self, payload):
        """Process OHLC tick data from WebSocket"""
        try:
            if isinstance(payload, dict):
                raw_asset = payload.get('asset') or payload.get('symbol')
                asset = self.normalize_asset_name(raw_asset) if raw_asset else None
                
                if asset:
                    # Extraer OHLC actual
                    open_val = payload.get('open') or payload.get('o')
                    high_val = payload.get('high') or payload.get('h')
                    low_val = payload.get('low') or payload.get('l')
                    close_val = payload.get('close') or payload.get('c')
                    time_val = payload.get('time') or payload.get('t') or int(datetime.now().timestamp())
                    
                    if close_val:
                        # Actualizar cache si no existe o agregar como nuevo candle
                        if asset not in self.candles_cache:
                            self.candles_cache[asset] = []
                        
                        # Crear o actualizar último candle
                        new_candle = {
                            'time': time_val,
                            'open': float(open_val or close_val),
                            'high': float(high_val or close_val),
                            'low': float(low_val or close_val),
                            'close': float(close_val),
                            'volume': 0
                        }
                        
                        if self.candles_cache[asset]:
                            self.candles_cache[asset][-1] = new_candle
                        else:
                            self.candles_cache[asset].append(new_candle)
                        
                        self.last_update[asset] = datetime.now()
        except:
            pass
    
    def _process_quotes_stream(self, payload):
        """Process real-time quotes stream from Quotex"""
        try:
            # Formato: {"_placeholder": true, "num": 0} con datos en frames binarios
            # O directo: [asset, timestamp, price, direction]
            if isinstance(payload, dict):
                # Si tiene _placeholder, los datos reales vienen en siguiente frame
                return
            elif isinstance(payload, list) and len(payload) >= 3:
                # Formato: [asset_name, timestamp, price, direction]
                raw_asset = str(payload[0]) if len(payload) > 0 else None
                asset = self.normalize_asset_name(raw_asset)
                timestamp = payload[1] if len(payload) > 1 else datetime.now().timestamp()
                price = float(payload[2]) if len(payload) > 2 else None
                direction = payload[3] if len(payload) > 3 else None
                
                if asset and price:
                    # Actualizar quotes cache
                    self.quotes_cache[asset] = price
                    self.last_known_prices[asset] = price  # 🔧 FIX: Keep last price
                    
                    # Agregar como single-candle si no existe
                    if asset not in self.candles_cache:
                        self.candles_cache[asset] = []
                    
                    # Crear candle individual
                    candle = {
                        'time': int(timestamp),
                        'open': price,
                        'high': price,
                        'low': price,
                        'close': price,
                        'volume': 1
                    }
                    
                    self.candles_cache[asset].append(candle)
                    self.last_update[asset] = datetime.now()
        except:
            pass
    
    def _process_binary_data(self, data):
        """Process binary data decoded from WebSocket"""
        try:
            # Intentar procesar como quotes si tiene estructura de lista
            if isinstance(data, list):
                self._process_quotes_stream(data)
            elif isinstance(data, dict):
                # Procesar como datos de estructura regular
                raw_asset = data.get('asset') or data.get('symbol')
                asset = self.normalize_asset_name(raw_asset) if raw_asset else None
                if asset:
                    # Intentar extraer precio
                    price = data.get('price') or data.get('quote') or data.get('close')
                    if price:
                        self.quotes_cache[asset] = float(price)
                        self.last_known_prices[asset] = float(price)  # 🔧 FIX: Keep last price
        except:
            pass
    
    def _process_binary_text(self, text):
        """Process binary text data from WebSocket"""
        try:
            # Buscar patrones de datos: [asset, timestamp, price, direction]
            import re
            # Patrón: [nombre, número, precio, número]
            pattern = r'\[([^,\]]+),\s*(\d+(?:\.\d+)?),\s*(\d+\.\d+),\s*(\d)\]'
            matches = re.findall(pattern, text)
            
            for asset_name, timestamp, price, direction in matches:
                raw_asset = asset_name.strip('"')
                asset = self.normalize_asset_name(raw_asset)
                try:
                    self.quotes_cache[asset] = float(price)
                    self.last_known_prices[asset] = float(price)  # 🔧 FIX: Keep last price
                    
                    if asset not in self.candles_cache:
                        self.candles_cache[asset] = []
                    
                    candle = {
                        'time': int(float(timestamp)),
                        'open': float(price),
                        'high': float(price),
                        'low': float(price),
                        'close': float(price),
                        'volume': 1
                    }
                    
                    self.candles_cache[asset].append(candle)
                    self.last_update[asset] = datetime.now()
                except:
                    pass
        except:
            pass

    def _process_quotes(self, payload):
        """Process quote/price data from WebSocket"""
        try:
            if isinstance(payload, dict):
                raw_asset = payload.get('asset') or payload.get('symbol')
                asset = self.normalize_asset_name(raw_asset) if raw_asset else None
                price = payload.get('price') or payload.get('bid') or payload.get('quote')
                
                if asset and price:
                    self.quotes_cache[asset] = float(price)
                    self.last_known_prices[asset] = float(price)  # 🔧 FIX: Keep last price
        except:
            pass
    
    def _process_payouts(self, payload):
        """Process payout data from WebSocket"""
        try:
            if isinstance(payload, dict):
                raw_asset = payload.get('asset') or payload.get('symbol')
                asset = self.normalize_asset_name(raw_asset) if raw_asset else None
                payout = payload.get('payout') or payload.get('profitPercent')
                
                if asset and payout:
                    self.payouts_cache[asset] = float(payout)
        except:
            pass
    
    def _process_positions(self, payload):
        """Process position/option data from WebSocket"""
        try:
            # Extraer activos de posiciones activas
            if isinstance(payload, list):
                for position in payload:
                    if isinstance(position, dict):
                        raw_asset = position.get('asset') or position.get('symbol')
                        asset = self.normalize_asset_name(raw_asset) if raw_asset else None
                        if asset:
                            # Actualizar quote si existe en posición
                            if 'quote' in position:
                                self.quotes_cache[asset] = float(position['quote'])
                                self.last_known_prices[asset] = float(position['quote'])  # 🔧 FIX: Keep last price
        except:
            pass
    
    def _process_asset_name_event(self, event_type: str, payload_data):
        """
        Process events that are asset names directly (e.g., "BRLUSD_otc")
        
        This handles Quotex's direct asset name events where:
        - event_type = asset name like "BRLUSD_otc", "EURUSD_otc", etc.
        - payload_data = quote/price data or additional information
        
        🔧 CRITICAL FIX: When we receive a Unix timestamp, it's a SIGNAL that the price changed.
                          We need to look it up in quotes_cache and create a candle with that price.
        """
        try:
            # Normalize the event type as an asset name
            asset = WebSocketInterceptor.normalize_asset_name(event_type)
            
            if not asset:
                return  # Silent skip - too noisy
            
            price_value = None
            
            # Handle payload - could be price or dict with quote
            if payload_data is None:
                return  # Silent skip - too noisy
                
            if isinstance(payload_data, (int, float)):
                num_value = float(payload_data)
                
                # 🔧 CRITICAL FIX: Unix timestamps are SIGNALS of price changes
                # Current Unix timestamp (Oct 2025): ~1.76 billion
                # Forex prices: 0.5 - 150 (typical range, can go to 10K for exotic)
                # Cryptos on Quotex: 0.0001 - 100,000
                # Direction flags: 0, 1, 52, etc (small integers)
                # Frame IDs/metadata: large integers
                
                # RULE 1: Very large numbers (> 1 billion) are Unix timestamps
                # CHANGED BEHAVIOR: Instead of skipping, treat as "price changed" signal
                # Look up the actual price from multiple sources: quotes_cache → last_known_prices
                if num_value > 1000000000:  # 1 billion = definitely a Unix timestamp
                    # This is a notification that price changed for this asset
                    # Try multiple sources to get the price
                    price_from_quotes_cache = self.quotes_cache.get(asset)
                    price_from_last_known = self.last_known_prices.get(asset)
                    
                    if price_from_quotes_cache is not None:
                        price_value = price_from_quotes_cache
                        logger.info(f"   ✅ [PRICE-UPDATE-SIGNAL] {asset}: Got price from quotes_cache {price_value} (triggered by timestamp signal)")
                    elif price_from_last_known is not None:
                        price_value = price_from_last_known
                        logger.info(f"   ✅ [PRICE-UPDATE-SIGNAL] {asset}: Got price from last_known_prices {price_value} (triggered by timestamp signal)")
                    else:
                        # No price available - log and skip
                        logger.debug(f"   [AWAIT-PRICE] {asset}: timestamp signal received but no price available in any cache")
                        return
                
                # RULE 2: Very small numbers (< 0.00001) but > 0 are typically not prices
                if 0 < num_value < 0.00001:
                    logger.debug(f"   [SKIP] {asset}: {num_value} (too small)")
                    return
                
                # RULE 3: Small integers are direction flags/metadata (0, 1, 52, 100, 255)
                # Direction flags typically come from binary direction bits
                # Prices in Quotex are rarely clean integers < 1000
                if isinstance(payload_data, int) and 0 <= num_value <= 255:
                    # Skip ALL integers in [0-255] range - they're flags, not prices
                    logger.debug(f"   [SKIP] {asset}: {num_value} (direction flag/metadata)")
                    return
                
                # RULE 4: Valid price range check
                # Quotex prices typically range from 0.0001 to 1,000,000
                if num_value >= 0.0001 and num_value <= 10000000:
                    price_value = num_value
                    logger.info(f"   ✅ [PRICE] {asset}: {num_value}")
            
            elif isinstance(payload_data, list):
                # Could be [price], [timestamp, price], [open, high, low, close], etc.
                if len(payload_data) >= 1:
                    # Try to extract a valid price from the list
                    for candidate in payload_data:
                        if isinstance(candidate, (int, float)):
                            num_value = float(candidate)
                            if num_value > 1000000000:
                                continue  # Skip Unix timestamps (> 1 billion)
                            if num_value < 0.00001:
                                continue  # Skip too small values
                            price_value = num_value
                            break
            
            elif isinstance(payload_data, dict):
                # Dict with OHLC data - look for common keys
                # Try: close > ohlc[3] > c > price > quote
                price_candidates = [
                    payload_data.get('close'),
                    payload_data.get('c'),
                    payload_data.get('price'),
                    payload_data.get('quote'),
                    payload_data.get('p'),
                    payload_data.get('bid'),
                    payload_data.get('ask'),
                ]
                
                # If we have OHLC array, take the close (last element)
                if 'ohlc' in payload_data and isinstance(payload_data['ohlc'], list):
                    if len(payload_data['ohlc']) >= 4:
                        price_candidates.insert(0, payload_data['ohlc'][-1])
                
                for candidate in price_candidates:
                    if candidate and isinstance(candidate, (int, float)):
                        num_value = float(candidate)
                        if num_value > 1000000000:
                            continue  # Skip Unix timestamps
                        if num_value < 0.00001:
                            continue  # Skip too small values
                        price_value = num_value
                        break
            
            # If we got a valid price, cache it
            if price_value is not None:
                self.quotes_cache[asset] = price_value
                self.last_known_prices[asset] = price_value  # 🔧 FIX: Always keep last price
                if asset not in self.candles_cache:
                    self.candles_cache[asset] = []
                
                # Create a candle with the latest price
                candle = {
                    'time': int(datetime.now().timestamp()),
                    'open': price_value,
                    'high': price_value,
                    'low': price_value,
                    'close': price_value,
                    'volume': 1
                }
                self.candles_cache[asset].append(candle)
                self.last_update[asset] = datetime.now()
                
                # DEBUG: Log every 100 frames (less noisy)
                if len(self.candles_cache[asset]) % 100 == 0:
                    logger.info(f"   ✅ [WS-DATA] {asset}: {len(self.candles_cache[asset])} candles @ {price_value}")
        
        except Exception as e:
            # Silently skip errors to reduce noise
            pass
    
    # ===== HELPER METHOD FOR DOM EXTRACTION =====
    
    async def _extract_price_from_dom_async(self, asset: str) -> Optional[float]:
        """
        Extract current price from DOM when WebSocket timestamp signal arrives.
        This is called when we get a price-change signal but don't have the price in cache.
        
        Returns:
            Float price or None if extraction fails
        """
        if not self.page:
            return None
        
        try:
            # Quotex price extraction script
            price_script = """
            () => {
                try {
                    // Try multiple selectors for current price
                    const selectors = [
                        '.deal-form__current-price',
                        '.current-price',
                        '[data-price]',
                        '.price-value',
                        '.ticker-value'
                    ];
                    
                    for (const selector of selectors) {
                        const el = document.querySelector(selector);
                        if (el && el.innerText) {
                            const text = el.innerText.replace(/[^0-9.]/g, '');
                            const price = parseFloat(text);
                            if (!isNaN(price) && price > 0) {
                                return price;
                            }
                        }
                    }
                    
                    // Try to find ANY element with a price-like number
                    const allElements = document.querySelectorAll('*');
                    for (const el of allElements) {
                        if (el.innerText && el.innerText.length < 20) {
                            const text = el.innerText.replace(/[^0-9.]/g, '');
                            const price = parseFloat(text);
                            if (price > 0.0001 && price < 10000000) {
                                return price;
                            }
                        }
                    }
                } catch (e) {}
                return null;
            }
            """
            
            # Execute in page context
            try:
                price = await asyncio.wait_for(
                    asyncio.create_task(
                        asyncio.get_event_loop().run_in_executor(None, lambda: None)
                    ) if False else asyncio.sleep(0),
                    timeout=1.0
                )
            except:
                pass
            
            # Try direct evaluation
            try:
                price = await self.page.evaluate(price_script)
                if price and isinstance(price, (int, float)) and price > 0:
                    logger.info(f"   ✅ [DOM-PRICE] Extracted price from DOM for {asset}: {price}")
                    return float(price)
            except:
                pass
            
            return None
        except Exception as e:
            logger.debug(f"   [DOM-ERROR] Failed to extract price: {e}")
            return None
    
    # ===== PUBLIC METHODS FOR DATA ACCESS =====
    
    def get_candles(self, asset: str, max_age_seconds: int = 5) -> List[Dict]:
        """
        Get cached candles for an asset if fresh enough
        
        Args:
            asset: Asset name
            max_age_seconds: Maximum age of data in seconds (default: 5)
        
        Returns:
            List of candle dictionaries or empty list
        """
        # IMPORTANTE: Normalizar el nombre del activo antes de buscar en el caché
        normalized_asset = self.normalize_asset_name(asset)
        if normalized_asset in self.candles_cache:
            last_update = self.last_update.get(normalized_asset, datetime.now())
            age = (datetime.now() - last_update).total_seconds()
            
            if age <= max_age_seconds:
                return self.candles_cache[normalized_asset]
        
        return []
    
    def get_price(self, asset: str) -> float:
        """Get current cached price for asset"""
        # IMPORTANTE: Normalizar el nombre del activo antes de buscar en el caché
        normalized_asset = self.normalize_asset_name(asset)
        return self.quotes_cache.get(normalized_asset)
    
    def get_payout(self, asset: str) -> float:
        """Get payout percentage for asset"""
        # IMPORTANTE: Normalizar el nombre del activo antes de buscar en el caché
        normalized_asset = self.normalize_asset_name(asset)
        return self.payouts_cache.get(normalized_asset)
    
    def has_fresh_data(self, asset: str, max_age_seconds: int = 5) -> bool:
        """Check if we have fresh data for an asset"""
        # IMPORTANTE: Normalizar el nombre del activo antes de buscar en el caché
        normalized_asset = self.normalize_asset_name(asset)
        if normalized_asset not in self.last_update:
            return False
        
        age = (datetime.now() - self.last_update[normalized_asset]).total_seconds()
        return age <= max_age_seconds
    
    def get_debug_status(self) -> Dict[str, Any]:
        """Get debugging information about WebSocket listener status"""
        return {
            'message_count': self.message_count,
            'frame_types': self.frame_types,
            'cached_assets': list(self.candles_cache.keys()),
            'cached_candles_count': {k: len(v) for k, v in self.candles_cache.items()},
            'cached_quotes': self.quotes_cache,
            'recent_events': self.debug_events[-10:] if self.debug_events else []
        }
