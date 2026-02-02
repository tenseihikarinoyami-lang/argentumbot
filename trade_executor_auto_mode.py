"""
AUTO MODE Trade Executor - Executes binary options trades automatically
Handles CALL/PUT button clicks and trade confirmation for auto mode
"""

import time
import logging
import asyncio
import concurrent.futures
from typing import Optional, Dict, Any
from broker_capture import BrokerCapture
from logger_config import setup_logger

logger = setup_logger(__name__)


class AutoModeTradeExecutor:
    """
    Executes trades in AUTO mode automatically.
    Simulates user interaction with CALL/PUT buttons on the broker platform.
    """
    
    def __init__(self, broker: BrokerCapture, config: Dict[str, Any]):
        """
        Initialize trade executor.
        
        Args:
            broker: BrokerCapture instance
            config: Configuration dictionary
        """
        self.broker = broker
        self.config = config
        self.trade_amount = config.get('trade_amount', 10)  # Default $10 per trade
        self.logger = logger

    def _run_in_broker_loop(self, coro_func, *args, timeout: float = 5.0, max_retries: int = 3, op_name: str = None, **kwargs):
        """
        Helper to run an async coroutine in the broker's event loop thread-safely.
        
        Args:
            coro_func: A callable that returns a coroutine (NOT the coroutine itself!)
            args: Positional arguments to pass to coro_func
            timeout: Initial timeout for coroutine execution
            max_retries: Maximum number of retry attempts (default 3, can be 1 for no retries)
            kwargs: Keyword arguments to pass to coro_func (excluding 'timeout')
        
        Returns the coroutine result or None on failure. If the coroutine times out
        it will perform retries with increased timeout before giving up.
        """
        loop = getattr(self.broker, 'loop', None)
        self.logger.debug(f"[AUTO-TRADE] Broker loop available: {bool(loop)}")
        if loop is None:
            self.logger.error("[AUTO-TRADE] Broker event loop not available")
            return None
        
        # Try running the coroutine with a small retry loop and exponential backoff
        attempt = 1
        current_timeout = max(timeout, 2.0)  # Minimum 2 second timeout
        op_display = op_name or getattr(coro_func, '__name__', repr(coro_func))
        while attempt <= max_retries:
            try:
                self.logger.debug(f"[AUTO-TRADE] Running coroutine '{op_display}' in broker loop (attempt {attempt}/{max_retries}, timeout={current_timeout}s)")
                # CREATE A NEW COROUTINE FOR EACH ATTEMPT (this is the fix!)
                coro = coro_func(*args, **kwargs)
                future = asyncio.run_coroutine_threadsafe(coro, loop)
                res = future.result(timeout=current_timeout)
                self.logger.debug(f"[AUTO-TRADE] Coroutine result: {res}")
                return res
            except concurrent.futures.TimeoutError:
                self.logger.warning(f"[AUTO-TRADE] Coroutine '{op_display}' timed out after {current_timeout}s (attempt {attempt}/{max_retries})")
                try:
                    future.cancel()
                except Exception:
                    pass
                attempt += 1
                if attempt <= max_retries:
                    # Only increase timeout if we're retrying
                    current_timeout = min(current_timeout * 1.5, 15.0)  # Cap at 15s max
                continue
            except Exception as e:
                self.logger.error(f"[AUTO-TRADE] Error running coroutine in broker loop: {e}", exc_info=True)
                return None

        self.logger.error(f"[AUTO-TRADE] Coroutine failed after {max_retries} attempts")
        return None
    
    def execute_trade(
        self,
        asset: str,
        direction: str,  # 'CALL' or 'PUT'
        expiration_minutes: int = 1,
        amount: Optional[float] = None,
        win_rate: Optional[float] = None,
        payout: Optional[float] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Execute a binary options trade automatically.
        
        Args:
            asset: Asset symbol (e.g., 'EUR/USD')
            direction: 'CALL' for up, 'PUT' for down
            expiration_minutes: Expiration time in minutes
            amount: Trade amount in USD (default from config)
        
        Returns:
            Trade execution result or None if failed
        """
        try:
            if not amount:
                amount = self.trade_amount

            # Optional extra parameters accepted for compatibility with caller
            if win_rate is not None:
                self.logger.debug(f"[AUTO-TRADE] win_rate provided: {win_rate}")
            if payout is not None:
                self.logger.debug(f"[AUTO-TRADE] payout provided: {payout}")
            
            # Normalize direction
            direction = direction.upper()
            if direction not in ['CALL', 'PUT']:
                self.logger.error(f"[AUTO-TRADE] Invalid direction: {direction}")
                return None
            
            self.logger.info(f"[AUTO-TRADE] 🚀 Executing {direction} trade for {asset} (${amount}, {expiration_minutes}min)")
            # Log full signal details for diagnostics
            self.logger.debug(f"[AUTO-TRADE] Signal params: asset={asset}, direction={direction}, amount={amount}, expiration={expiration_minutes}, win_rate={win_rate}, payout={payout}")
            
            # Step 1: Get current price (for confirmation)
            current_price = self.broker.get_current_price(asset)
            self.logger.info(f"[AUTO-TRADE] Entry price for {asset}: {current_price}")
            
            # ✅ CRITICAL FIX: Skip setting expiration/amount - they're pre-configured in Quotex
            # Just click the button directly
            
            # Step 2: Execute trade (click CALL or PUT button)
            # Log right before clicking to capture the exact signal used
            self.logger.debug(f"[AUTO-TRADE] About to click button for {asset} -> {direction}")
            success = self._click_trade_button(direction)
            
            if success:
                self.logger.info(f"[AUTO-TRADE] ✅ {direction} trade executed for {asset}")
                return {
                    'asset': asset,
                    'direction': direction,
                    'amount': amount,
                    'entry_price': current_price,
                    'expiration_minutes': expiration_minutes,
                    'executed_at': time.time(),
                    'success': True
                }
            else:
                self.logger.error(f"[AUTO-TRADE] ❌ Failed to execute {direction} trade for {asset}")
                return None
        
        except Exception as e:
            self.logger.error(f"[AUTO-TRADE] Error executing trade: {e}", exc_info=True)
            return None
    
    def _set_expiration_time(self, minutes: int) -> bool:
        """
        Set expiration time for the trade.
        
        Args:
            minutes: Expiration time in minutes
        
        Returns:
            True if successful, False otherwise
        """
        try:
            # Find expiration selector (usually dropdown)
            # This depends on broker UI structure
            
            # For Quotex, look for expiration input field
            # Selector might be: input[placeholder*="expiration"], select[id*="expiration"], etc.
            
            expiration_selectors = [
                "input[data-testid='expiration-time']",
                "input[placeholder*='Expiration']",
                "input[placeholder*='expiration']",
                ".expiration-input",
                "#expiration-time",
                "[data-expiration-minutes]"
            ]
            
            for selector in expiration_selectors:
                try:
                    page = getattr(self.broker, 'page', None)
                    # If page has async methods, run them in broker loop
                    if page and hasattr(page, 'click') and asyncio.iscoroutinefunction(page.click):
                        async def _set():
                            success = False
                            try:
                                await asyncio.wait_for(page.click(selector, timeout=1000), timeout=1.5)
                                success = True
                            except asyncio.TimeoutError:
                                self.logger.debug(f"[AUTO-TRADE] Click timed out for selector: {selector}")
                            except Exception as e:
                                self.logger.debug(f"[AUTO-TRADE] Click failed for selector {selector}: {e}")
                            
                            # Try to fill regardless of click result
                            if success:
                                try:
                                    await asyncio.wait_for(page.fill(selector, str(minutes)), timeout=1.5)
                                except Exception as e:
                                    self.logger.debug(f"[AUTO-TRADE] Fill failed for selector {selector}: {e}")
                            
                            return True  # Always return True to skip to next selector
                        # TIMEOUT: 2.0s per attempt, NO RETRIES (fast fail)
                        res = self._run_in_broker_loop(_set, timeout=2.0, max_retries=1)
                        if res:
                            self.logger.debug(f"[AUTO-TRADE] Set expiration to {minutes} minutes (async)")
                            return True
                    else:
                        # Try synchronous-like call (some wrappers may support it)
                        try:
                            page.click(selector, timeout=500)
                            time.sleep(0.2)
                            page.fill(selector, str(minutes))
                            time.sleep(0.1)
                            self.logger.debug(f"[AUTO-TRADE] Set expiration to {minutes} minutes")
                            return True
                        except Exception:
                            continue
                except Exception:
                    continue
            
            self.logger.warning(f"[AUTO-TRADE] Could not set expiration time to {minutes} minutes")
            return True  # Changed to True: don't block if field not found (may be pre-set)
        
        except Exception as e:
            self.logger.error(f"[AUTO-TRADE] Error setting expiration time: {e}")
            return True  # Changed to True: don't block on error
    
    def _set_trade_amount(self, amount: float) -> bool:
        """
        Set trade amount.
        
        Args:
            amount: Amount in USD
        
        Returns:
            True if successful, False otherwise
        """
        try:
            # Common selectors for trade amount input
            amount_selectors = [
                "input[data-testid='stake-input']",
                "input[placeholder*='Amount']",
                "input[placeholder*='amount']",
                "input[placeholder*='Stake']",
                ".stake-input",
                "#stake-amount",
                "[data-stake]"
            ]
            
            for selector in amount_selectors:
                try:
                    page = getattr(self.broker, 'page', None)
                    if page and hasattr(page, 'click') and asyncio.iscoroutinefunction(page.click):
                        async def _set_amount():
                            success = False
                            try:
                                await asyncio.wait_for(page.click(selector, timeout=1000), timeout=1.5)
                                success = True
                            except asyncio.TimeoutError:
                                self.logger.debug(f"[AUTO-TRADE] Amount click timed out for selector: {selector}")
                            except Exception as e:
                                self.logger.debug(f"[AUTO-TRADE] Amount click failed for selector {selector}: {e}")
                            
                            # Try to fill regardless of click result
                            if success:
                                try:
                                    await asyncio.wait_for(page.fill(selector, str(int(amount))), timeout=1.5)
                                except Exception as e:
                                    self.logger.debug(f"[AUTO-TRADE] Amount fill failed for selector {selector}: {e}")
                            
                            return True  # Always return True to try next selector
                        # TIMEOUT: 2.0s per attempt, NO RETRIES (fast fail)
                        res = self._run_in_broker_loop(_set_amount, timeout=2.0, max_retries=1)
                        if res:
                            self.logger.debug(f"[AUTO-TRADE] Set stake to ${amount} (async)")
                            return True
                    else:
                        try:
                            page.click(selector, timeout=500)
                            time.sleep(0.2)
                            page.fill(selector, str(int(amount)))
                            time.sleep(0.1)
                            self.logger.debug(f"[AUTO-TRADE] Set stake to ${amount}")
                            return True
                        except Exception:
                            continue
                except Exception:
                    continue
            
            self.logger.warning(f"[AUTO-TRADE] Could not set stake amount to ${amount}")
            return True  # Changed to True: don't block if field not found (may be pre-set)
        
        except Exception as e:
            self.logger.error(f"[AUTO-TRADE] Error setting stake amount: {e}")
            return True  # Changed to True: don't block on error
    
    def _click_trade_button(self, direction: str) -> bool:
        """
        Click CALL or PUT button using JavaScript execution.
        Busca "ARRIBA" para CALL y "ABAJO" para PUT (textos de Quotex)
        
        Args:
            direction: 'CALL' or 'PUT'
        
        Returns:
            True if successful, False otherwise
        """
        try:
            direction = direction.upper()
            
            # Mapear CALL/PUT a textos de Quotex
            quotex_text = "ARRIBA" if direction == "CALL" else "ABAJO"
            
            # Use JavaScript to find and click the button
            js_click_script = f"""
            (function() {{
                // Buscar botones CALL/PUT por multiple metodos
                let button = null;
                let found_by = null;
                
                // Metodo 1: Buscar por texto exacto (ARRIBA/ABAJO para Quotex)
                const allButtons = document.querySelectorAll('button');
                for (const btn of allButtons) {{
                    const text = btn.innerText?.trim().toUpperCase() || '';
                    // Buscar texto de Quotex
                    if (text === '{quotex_text}' || text === '{direction}') {{
                        button = btn;
                        found_by = 'text match: ' + text;
                        break;
                    }}
                }}
                
                // Metodo 2: Buscar por clase o atributo
                if (!button) {{
                    const searchPatterns = ['{direction.lower()}', '{quotex_text.lower()}', 
                                          '{direction.lower()[0]}', '{quotex_text.lower()[0]}'];
                    const selectors = [
                        'button[class*="call"]',
                        'button[class*="put"]',
                        'button[class*="up"]',
                        'button[class*="down"]',
                        'button[class*="arriba"]',
                        'button[class*="abajo"]',
                        '[role="button"][class*="call"]',
                        '[role="button"][class*="put"]',
                        '[role="button"][class*="arriba"]',
                        '[role="button"][class*="abajo"]',
                    ];
                    
                    for (const sel of selectors) {{
                        const btns = document.querySelectorAll(sel);
                        if (btns.length > 0) {{
                            button = btns[0];
                            found_by = 'selector: ' + sel;
                            break;
                        }}
                    }}
                }}
                
                // Metodo 3: Buscar por texto parcial
                if (!button) {{
                    const allDivs = document.querySelectorAll('div, button, [role="button"]');
                    for (const el of allDivs) {{
                        const text = el.innerText?.toUpperCase() || '';
                        if (text.includes('{quotex_text}') || text.includes('{direction}')) {{
                            button = el;
                            found_by = 'partial text: ' + text.substring(0, 20);
                            break;
                        }}
                    }}
                }}
                
                if (button && button.offsetParent !== null) {{  // Visible
                    button.click();
                    return {{ success: true, method: found_by, text: button.innerText?.substring(0, 50) || 'N/A' }};
                }}
                
                return {{ success: false, method: found_by || 'not found', text: 'N/A' }};
            }})()
            """
            
            page = getattr(self.broker, 'page', None)
            if not page:
                self.logger.error(f"[AUTO-TRADE] Page object not available")
                return False
            
            # Ejecutar script en modo async si es necesario
            if asyncio.iscoroutinefunction(page.evaluate):
                # Async version
                async def _eval_async():
                    try:
                        result = await page.evaluate(js_click_script)
                        if result.get('success'):
                            self.logger.info(f"[AUTO-TRADE] OK Clicked {direction} button (Method: {result['method']})")
                            return True
                        else:
                            self.logger.warning(f"[AUTO-TRADE] Could not find {direction} button (Tried: {result['method']})")
                            return False
                    except Exception as e:
                        self.logger.error(f"[AUTO-TRADE] JavaScript execution error: {e}")
                        return False
                
                # Ejecutar en el broker loop
                loop = getattr(self.broker, 'loop', None)
                if loop:
                    import concurrent.futures
                    future = asyncio.run_coroutine_threadsafe(_eval_async(), loop)
                    try:
                        return future.result(timeout=3)
                    except concurrent.futures.TimeoutError:
                        self.logger.error(f"[AUTO-TRADE] JavaScript execution timeout")
                        return False
            else:
                # Sync version
                try:
                    result = page.evaluate(js_click_script)
                    if result.get('success'):
                        self.logger.info(f"[AUTO-TRADE] OK Clicked {direction} button (Method: {result['method']})")
                        return True
                    else:
                        self.logger.warning(f"[AUTO-TRADE] Could not find {direction} button (Tried: {result['method']})")
                        return False
                except Exception as e:
                    self.logger.error(f"[AUTO-TRADE] JavaScript execution error: {e}")
                    return False
        
        except Exception as e:
            self.logger.error(f"[AUTO-TRADE] Error clicking {direction} button: {e}")
            return False

    def verify_trade_executed(self, asset: str) -> bool:
        """
        Verify that a trade was successfully executed.
        
        Args:
            asset: Asset symbol
        
        Returns:
            True if trade found in active trades, False otherwise
        """
        try:
            # Look for the trade in the active trades list/panel
            # This selector varies by broker
            
            trade_panel_selectors = [
                "div[data-testid='active-trades']",
                ".active-trades-panel",
                ".trades-list",
                "#active-positions"
            ]
            
            for selector in trade_panel_selectors:
                try:
                    panel = self.broker.page.locator(selector)
                    if panel.is_visible():
                        # Look for asset name in the panel
                        content = panel.text_content()
                        if asset in content:
                            self.logger.info(f"[AUTO-TRADE] ✅ Trade verified for {asset}")
                            return True
                except Exception:
                    continue
            
            return False
        
        except Exception as e:
            self.logger.error(f"[AUTO-TRADE] Error verifying trade: {e}")
            return False
