"""
News Filter - Fetches and filters economic news events that may impact trading.

Type Hints: Phase 3 Implementation
- All methods have proper type annotations
- Thread-safe news event filtering with background updates
"""

import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta, date
import threading
import time
import pytz
from typing import Dict, List, Tuple, Optional, Any
from logger_config import setup_logger

logger = setup_logger(__name__)


class NewsFilter:
    """Manages economic news events and checks trading safety windows."""
    
    def __init__(self, impact_level: Optional[List[str]] = None, block_window_minutes: int = 30) -> None:
        """
        Initialize news filter with background fetching.
        
        Args:
            impact_level: List of impact levels to track (default: ['High'])
            block_window_minutes: Minutes before/after event to block trading
        """
        self.news_events: List[Dict[str, Any]] = []
        self.impact_level: List[str] = impact_level if impact_level is not None else ['High']
        self.block_window: timedelta = timedelta(minutes=block_window_minutes)
        self.lock: threading.Lock = threading.Lock()
        self.running: bool = True
        
        # Start background news fetch thread
        self.thread: threading.Thread = threading.Thread(target=self._background_fetch, daemon=True)
        self.thread.start()
        logger.info(f"NewsFilter initialized with impact levels: {self.impact_level}")

    def _background_fetch(self) -> None:
        """Background thread that periodically fetches news updates."""
        while self.running:
            self.fetch_news()
            # Update every 4 hours
            time.sleep(4 * 60 * 60)

    def fetch_news(self) -> None:
        """
        Fetch and parse economic calendar from Investing.com.
        
        Extracts high-impact economic events and stores them with UTC timestamps.
        Runs in background thread to avoid blocking main trading loop.
        """
        logger.info("[NEWS] Updating economic news calendar...")
        headers: Dict[str, str] = {'User-Agent': 'Mozilla/5.0'}
        try:
            # Investing.com provides predictable HTML structure
            response = requests.get(
                "https://www.investing.com/economic-calendar/",
                headers=headers,
                timeout=10
            )
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            
            events_table = soup.find('table', id='economicCalendarData')
            if not events_table:
                logger.warning("Could not find economic calendar table")
                return

            new_events: List[Dict[str, Any]] = []
            today_str: str = datetime.now(pytz.utc).strftime('%Y-%m-%d')

            for row in events_table.find_all('tr', class_='js-event-item'):
                # Filter by impact level
                impact_span = row.find('td', class_='sentiment')
                if not impact_span:
                    continue
                
                impact_title = impact_span.get('data-img_key', '').replace('bull', '')
                impact: str = 'High' if impact_title == '3' else 'Medium' if impact_title == '2' else 'Low'

                if impact in self.impact_level:
                    time_elem = row.find('td', class_='time')
                    currency_elem = row.find('td', class_='flagCur')
                    
                    if not time_elem or not currency_elem:
                        continue
                    
                    time_str: str = time_elem.text.strip()
                    currency: str = currency_elem.text.strip()
                    
                    if time_str and currency:
                        try:
                            # Combine today's date with event time
                            event_dt_naive: datetime = datetime.strptime(
                                f"{today_str} {time_str}",
                                '%Y-%m-%d %H:%M'
                            )
                            # Convert from Eastern time (Investing.com server timezone)
                            eastern = pytz.timezone('US/Eastern')
                            event_dt_aware: datetime = eastern.localize(event_dt_naive).astimezone(pytz.utc)
                            
                            new_events.append({
                                'currency': currency,
                                'time': event_dt_aware,
                                'impact': impact
                            })
                        except ValueError as e:
                            logger.debug(f"Could not parse event time {time_str}: {e}")
                            continue
            
            with self.lock:
                self.news_events = new_events
            logger.info(f"[OK] Calendar updated: {len(self.news_events)} high-impact events found")

        except requests.RequestException as e:
            logger.error(f"Failed to fetch news: {e}")
        except Exception as e:
            logger.error(f"Unexpected error fetching news: {e}")

    def is_safe_to_trade(self, asset: str) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Check if it's safe to trade an asset based on economic news events.
        
        Checks if any scheduled high-impact economic events affect the asset's
        currencies within the configured block window before/after event time.
        
        Args:
            asset: Asset symbol (e.g., 'EUR/USD', 'EUR/USD (OTC)')
            
        Returns:
            Tuple of (is_safe, affected_currency, event_impact) where:
            - is_safe: True if no blocking events
            - affected_currency: Currency code of blocking event (if any)
            - event_impact: Impact level of blocking event (if any)
        """
        # Extract currency codes from asset pair ("EUR/USD" -> {'EUR', 'USD'})
        clean_asset: str = asset.split(' ')[0].replace('/', '')
        currencies: set = {clean_asset[:3], clean_asset[3:6]}
        now_utc: datetime = datetime.now(pytz.utc)
        
        with self.lock:
            for event in self.news_events:
                if event['currency'] in currencies:
                    time_diff: timedelta = abs(event['time'] - now_utc)
                    # Check if within block window BEFORE or AFTER event
                    if time_diff < self.block_window:
                        logger.warning(
                            f"📰 NEWS ALERT: {event['currency']} event near. "
                            f"Pausing {asset}."
                        )
                        return (False, event['currency'], event['impact'])
        return (True, None, None)

    def stop(self) -> None:
        """Stop background news fetching thread."""
        logger.info("Stopping news filter")
        self.running = False