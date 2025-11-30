"""
API Scraper for Crazy Time Data
Alternative method when WebSocket is not available
"""

import asyncio
import aiohttp
import logging
from datetime import datetime
from typing import Dict, List, Optional
import random

logger = logging.getLogger(__name__)


class CrazyTimeAPIScraper:
    def __init__(self, base_url: str = None):
        self.base_url = base_url or "https://api.example.com/crazytime"
        self.session = None
        self.running = False
        self.poll_interval = 2  # seconds
        self.last_round_id = None

    async def create_session(self):
        """Create aiohttp session with browser-like headers"""
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Referer': 'https://www.evolution.com/',
            'Origin': 'https://www.evolution.com',
            'Connection': 'keep-alive',
            'Sec-Fetch-Dest': 'empty',
            'Sec-Fetch-Mode': 'cors',
            'Sec-Fetch-Site': 'same-origin',
        }

        timeout = aiohttp.ClientTimeout(total=30)
        self.session = aiohttp.ClientSession(headers=headers, timeout=timeout)
        logger.info("HTTP session created")

    async def close_session(self):
        """Close aiohttp session"""
        if self.session:
            await self.session.close()
            logger.info("HTTP session closed")

    async def fetch_current_round(self) -> Optional[Dict]:
        """Fetch current round data"""
        try:
            url = f"{self.base_url}/current"

            async with self.session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    return self.parse_round_data(data)
                else:
                    logger.warning(f"API returned status {response.status}")
                    return None

        except asyncio.TimeoutError:
            logger.warning("Request timeout")
            return None
        except Exception as e:
            logger.error(f"Fetch error: {e}")
            return None

    async def fetch_history(self, limit: int = 100) -> List[Dict]:
        """Fetch round history"""
        try:
            url = f"{self.base_url}/history?limit={limit}"

            async with self.session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    return [self.parse_round_data(r) for r in data.get('rounds', [])]
                else:
                    return []

        except Exception as e:
            logger.error(f"History fetch error: {e}")
            return []

    def parse_round_data(self, raw_data: Dict) -> Dict:
        """Parse raw API data into standard format"""
        return {
            'round_id': raw_data.get('id') or raw_data.get('round_id'),
            'segment': raw_data.get('segment') or raw_data.get('result'),
            'multiplier': raw_data.get('multiplier', 1),
            'bonus_triggered': raw_data.get('bonus', False),
            'timestamp': datetime.fromisoformat(raw_data.get('timestamp'))
            if raw_data.get('timestamp') else datetime.now(),
            'raw_data': raw_data
        }

    async def poll_loop(self, callback):
        """Continuous polling loop"""
        while self.running:
            try:
                # Fetch current round
                round_data = await self.fetch_current_round()

                if round_data and round_data['round_id'] != self.last_round_id:
                    # New round detected
                    self.last_round_id = round_data['round_id']
                    callback(round_data)
                    logger.info(f"New round: {round_data['segment']}")

                # Random delay to avoid detection
                delay = self.poll_interval + random.uniform(-0.5, 0.5)
                await asyncio.sleep(delay)

            except Exception as e:
                logger.error(f"Poll loop error: {e}")
                await asyncio.sleep(5)

    async def start_polling(self, callback):
        """Start polling for data"""
        if not self.session:
            await self.create_session()

        self.running = True
        logger.info("Starting API polling")

        # Load initial history
        history = await self.fetch_history()
        if history:
            logger.info(f"Loaded {len(history)} historical rounds")
            for round_data in history:
                callback(round_data)

        # Start polling
        await self.poll_loop(callback)

    async def stop_polling(self):
        """Stop polling"""
        self.running = False
        await self.close_session()
        logger.info("Polling stopped")


class HybridDataFeed:
    """Hybrid feed that tries WebSocket first, falls back to API polling"""

    def __init__(self, callback):
        self.callback = callback
        self.ws_feed = None
        self.api_scraper = None
        self.mode = None

    async def start(self, ws_url: str = None, api_url: str = None):
        """Start data feed with fallback"""

        # Try WebSocket first
        if ws_url:
            try:
                from data_feeds.websocket_client import CrazyTimeDataFeed
                self.ws_feed = CrazyTimeDataFeed(self.callback)
                await asyncio.wait_for(self.ws_feed.start(), timeout=10)
                self.mode = 'websocket'
                logger.info("Using WebSocket mode")
                return
            except Exception as e:
                logger.warning(f"WebSocket failed, falling back to API: {e}")

        # Fallback to API polling
        if api_url:
            self.api_scraper = CrazyTimeAPIScraper(api_url)
            await self.api_scraper.start_polling(self.callback)
            self.mode = 'api_polling'
            logger.info("Using API polling mode")
        else:
            raise Exception("No data source available")

    async def stop(self):
        """Stop data feed"""
        if self.ws_feed:
            await self.ws_feed.stop()
        if self.api_scraper:
            await self.api_scraper.stop_polling()