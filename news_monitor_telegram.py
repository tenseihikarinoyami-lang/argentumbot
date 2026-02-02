"""
News Monitor for Telegram - Fetches and sends forex/crypto news hourly
Monitors major financial news sources for forex, commodities, and crypto markets
"""

import threading
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import requests
from logger_config import setup_logger

logger = setup_logger(__name__)


class NewsMonitorTelegram:
    """
    Monitors financial news and sends updates to Telegram.
    
    Features:
    - Hourly news checks for forex, commodities, crypto
    - Fetches from multiple sources (NewsAPI, RSS feeds)
    - Sends formatted summaries with links
    - Integrates with Notifier for Telegram delivery
    """
    
    # News API endpoints
    NEWS_API_KEY = "demo"  # Replace with actual key
    NEWS_SOURCES = [
        "financial-times",
        "bloomberg",
        "cnbc",
        "economic-times",
        "the-wall-street-journal",
        "techcrunch",
        "coindesk",
        "cointelegraph"
    ]
    
    # Keywords for filtering relevant news
    FOREX_KEYWORDS = [
        "forex", "USD", "EUR", "GBP", "JPY", "CHF",
        "currency", "exchange rate", "central bank",
        "Fed", "ECB", "BoE", "inflation", "interest rates"
    ]
    
    CRYPTO_KEYWORDS = [
        "bitcoin", "ethereum", "crypto", "blockchain",
        "BTC", "ETH", "altcoin", "defi", "NFT",
        "cryptocurrency", "digital currency"
    ]
    
    COMMODITIES_KEYWORDS = [
        "gold", "silver", "oil", "crude", "WTI", "brent",
        "copper", "aluminum", "natural gas", "commodity"
    ]
    
    def __init__(self, notifier, check_interval_minutes: int = 60):
        """
        Initialize news monitor.
        
        Args:
            notifier: Notifier instance (from notifications.py)
            check_interval_minutes: How often to check for news (default: 60 = hourly)
        """
        self.notifier = notifier
        self.check_interval_minutes = check_interval_minutes
        self.last_news_check: Optional[datetime] = None
        self.running: bool = False
        self.thread: Optional[threading.Thread] = None
        self.processed_news: set = set()  # Track processed articles to avoid duplicates
        
        logger.info(f"[NEWS-MONITOR] Initialized with {check_interval_minutes}min check interval")
    
    def start(self) -> None:
        """Start the news monitoring thread."""
        if self.running:
            logger.warning("[NEWS-MONITOR] Already running")
            return
        
        self.running = True
        self.thread = threading.Thread(target=self._monitoring_loop, daemon=True, name="NewsMonitor")
        self.thread.start()
        logger.info("[NEWS-MONITOR] Started news monitoring thread")
    
    def stop(self) -> None:
        """Stop the news monitoring thread."""
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        logger.info("[NEWS-MONITOR] Stopped news monitoring thread")
    
    def _monitoring_loop(self) -> None:
        """Main monitoring loop - runs in background thread."""
        logger.info("[NEWS-MONITOR] Monitoring loop started")
        
        # Do initial check immediately
        self._check_and_send_news()
        
        while self.running:
            try:
                # Sleep for configured interval
                time.sleep(self.check_interval_minutes * 60)
                
                if self.running:
                    self._check_and_send_news()
            
            except Exception as e:
                logger.error(f"[NEWS-MONITOR] Error in monitoring loop: {e}")
                time.sleep(60)  # Sleep before retry on error
    
    def _check_and_send_news(self) -> None:
        """Check for news and send to Telegram if found."""
        try:
            logger.info("[NEWS-MONITOR] Checking for new financial news...")
            
            # Fetch news from various sources
            all_articles = self._fetch_news()
            
            if not all_articles:
                logger.info("[NEWS-MONITOR] No new relevant news found")
                return
            
            # Filter by relevance
            filtered_articles = self._filter_relevant_news(all_articles)
            
            if not filtered_articles:
                logger.info("[NEWS-MONITOR] No filtered news after relevance check")
                return
            
            # Send each article to Telegram
            for article in filtered_articles[:5]:  # Send top 5 most relevant
                self._send_news_to_telegram(article)
                time.sleep(2)  # Small delay between messages
            
            self.last_news_check = datetime.now()
            logger.info(f"[NEWS-MONITOR] Sent {len(filtered_articles[:5])} news items to Telegram")
        
        except Exception as e:
            logger.error(f"[NEWS-MONITOR] Error checking and sending news: {e}")
    
    def _fetch_news(self) -> List[Dict[str, Any]]:
        """
        Fetch news from multiple sources.
        
        Returns:
            List of article dictionaries
        """
        articles = []
        
        # Try multiple approaches to fetch news
        try:
            # Approach 1: Direct API call (if you have a key)
            articles.extend(self._fetch_from_newsapi())
        except Exception as e:
            logger.warning(f"[NEWS-MONITOR] NewsAPI fetch failed: {e}")
        
        try:
            # Approach 2: Web scraping from financial sites
            articles.extend(self._fetch_from_web())
        except Exception as e:
            logger.warning(f"[NEWS-MONITOR] Web scraping failed: {e}")
        
        # Remove duplicates based on title
        unique_articles = {}
        for article in articles:
            title = article.get('title', '').strip().lower()
            if title and title not in unique_articles:
                unique_articles[title] = article
        
        return list(unique_articles.values())
    
    def _fetch_from_newsapi(self) -> List[Dict[str, Any]]:
        """
        Fetch from NewsAPI.org if key is available.
        
        Returns:
            List of articles
        """
        articles = []
        
        if self.NEWS_API_KEY == "demo":
            return articles  # Skip if demo key
        
        try:
            keywords = ["forex OR cryptocurrency OR gold OR oil"]
            url = f"https://newsapi.org/v2/everything?q={keywords}&sortBy=publishedAt&language=en&apiKey={self.NEWS_API_KEY}"
            
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            if data.get('status') == 'ok':
                for article in data.get('articles', [])[:10]:
                    articles.append({
                        'title': article.get('title', ''),
                        'description': article.get('description', ''),
                        'url': article.get('url', ''),
                        'source': article.get('source', {}).get('name', ''),
                        'published_at': article.get('publishedAt', ''),
                        'image': article.get('urlToImage', '')
                    })
        
        except Exception as e:
            logger.debug(f"[NEWS-MONITOR] NewsAPI error: {e}")
        
        return articles
    
    def _fetch_from_web(self) -> List[Dict[str, Any]]:
        """
        Fetch news from financial websites via simple requests.
        
        Returns:
            List of articles
        """
        articles = []
        
        # List of financial news endpoints
        endpoints = [
            {
                'url': 'https://feeds.bloomberg.com/markets/news.rss',
                'source': 'Bloomberg'
            },
            {
                'url': 'https://feeds.finance.yahoo.com/rss/2.0/headline',
                'source': 'Yahoo Finance'
            },
        ]
        
        for endpoint in endpoints:
            try:
                response = requests.get(endpoint['url'], timeout=10)
                if response.status_code == 200:
                    # Simple XML parsing
                    content = response.text
                    if '<title>' in content:
                        # Extract titles (basic parsing)
                        titles = []
                        for line in content.split('\n'):
                            if '<title>' in line and '</title>' in line:
                                title = line.split('<title>')[1].split('</title>')[0]
                                if title and len(title) > 10:
                                    titles.append(title)
                        
                        # Add to articles
                        for title in titles[-5:]:  # Last 5 items
                            if title not in [a['title'] for a in articles]:
                                articles.append({
                                    'title': title,
                                    'url': endpoint['url'],
                                    'source': endpoint['source'],
                                    'published_at': datetime.now().isoformat()
                                })
            
            except Exception as e:
                logger.debug(f"[NEWS-MONITOR] Error fetching from {endpoint['url']}: {e}")
        
        return articles
    
    def _filter_relevant_news(self, articles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Filter articles by relevance to forex/crypto/commodities.
        
        Args:
            articles: List of articles
            
        Returns:
            Filtered and scored articles
        """
        scored_articles = []
        
        for article in articles:
            title = article.get('title', '').lower()
            description = article.get('description', '').lower()
            content = f"{title} {description}"
            
            # Skip if already processed
            if title in self.processed_news:
                continue
            
            # Score the article
            score = 0
            category = "Other"
            
            # Check for forex relevance
            if any(keyword.lower() in content for keyword in self.FOREX_KEYWORDS):
                score += 3
                category = "Forex"
            
            # Check for crypto relevance
            if any(keyword.lower() in content for keyword in self.CRYPTO_KEYWORDS):
                score += 2
                category = "Crypto"
            
            # Check for commodities relevance
            if any(keyword.lower() in content for keyword in self.COMMODITIES_KEYWORDS):
                score += 2
                category = "Commodities"
            
            if score > 0:
                article['relevance_score'] = score
                article['category'] = category
                scored_articles.append(article)
                self.processed_news.add(title)
        
        # Sort by relevance and return
        scored_articles.sort(key=lambda x: x.get('relevance_score', 0), reverse=True)
        return scored_articles
    
    def _send_news_to_telegram(self, article: Dict[str, Any]) -> None:
        """
        Send a news article to Telegram.
        
        Args:
            article: Article dictionary
        """
        try:
            title = article.get('title', 'Sin título')
            description = article.get('description', '')
            url = article.get('url', '')
            source = article.get('source', 'Unknown')
            category = article.get('category', 'Mercados')
            relevance_score = article.get('relevance_score', 0)
            
            # Format message
            message = (
                f"📰 *NOTICIA FINANCIERA* 📰\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"*Categoría:* {category}\n"
                f"*Relevancia:* {'🔴' * relevance_score}{'⚪' * (3 - relevance_score)}\n"
                f"*Fuente:* {source}\n\n"
                f"*{title}*\n\n"
            )
            
            if description:
                message += f"📝 {description[:200]}...\n\n" if len(description) > 200 else f"📝 {description}\n\n"
            
            if url:
                message += f"🔗 [Leer artículo completo]({url})\n"
            
            message += f"\n⏰ {datetime.now().strftime('%H:%M:%S')}"
            
            # Send to Telegram
            self.notifier.send_telegram_message(message)
            logger.info(f"[NEWS-MONITOR] Sent news: {title[:50]}...")
        
        except Exception as e:
            logger.error(f"[NEWS-MONITOR] Error sending news to Telegram: {e}")
