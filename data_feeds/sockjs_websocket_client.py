"""
SockJS Compatible WebSocket Client for Crazy Time
Handles Evolution Gaming's SockJS protocol
"""

import asyncio
import json
import logging
import random
import re
from datetime import datetime
from typing import Callable, Optional
import websockets
from websockets.exceptions import ConnectionClosed
import ssl

logger = logging.getLogger(__name__)


class SockJSWebSocketClient:
    """SockJS compatible WebSocket client"""

    def __init__(self, base_url: str, on_message: Callable, on_error: Callable = None):
        """
        Initialize SockJS WebSocket client

        Args:
            base_url: Base URL like "wss://socket.127348393.com/rtmsg/105"
            on_message: Callback for messages
            on_error: Callback for errors
        """
        self.base_url = base_url.rstrip('/websocket')
        self.on_message = on_message
        self.on_error = on_error
        self.websocket = None
        self.running = False
        self.reconnect_delay = 5
        self.max_reconnect_delay = 60
        self.heartbeat_interval = 25
        self.session_id = None

    def generate_server_id(self) -> str:
        """Generate random server ID (000-999)"""
        return str(random.randint(0, 999)).zfill(3)

    def generate_session_id(self) -> str:
        """Generate random session ID"""
        chars = 'abcdefghijklmnopqrstuvwxyz0123456789'
        return ''.join(random.choice(chars) for _ in range(8))

    def get_websocket_url(self) -> str:
        """Build complete SockJS WebSocket URL"""
        server_id = self.generate_server_id()
        session_id = self.generate_session_id()
        self.session_id = session_id

        # SockJS format: /server_id/session_id/websocket
        url = f"{self.base_url}/{server_id}/{session_id}/websocket"
        logger.info(f"Generated SockJS URL: {url}")
        return url

    async def connect(self):
        """Establish WebSocket connection"""
        try:
            url = self.get_websocket_url()

            # Headers to mimic browser
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate, br',
                'Cache-Control': 'no-cache',
                'Pragma': 'no-cache',
                'Sec-WebSocket-Extensions': 'permessage-deflate; client_max_window_bits',
            }

            # SSL context
            ssl_context = ssl.create_default_context()
            ssl_context.check_hostname = False
            ssl_context.verify_mode = ssl.CERT_NONE

            self.websocket = await websockets.connect(
                url,
                extra_headers=headers,
                ssl=ssl_context,
                ping_interval=None,  # SockJS handles heartbeat
                ping_timeout=None,
                max_size=10_000_000  # 10MB for large messages
            )

            logger.info(f"SockJS WebSocket connected: {url}")
            self.running = True
            self.reconnect_delay = 5

        except Exception as e:
            logger.error(f"Connection failed: {e}")
            if self.on_error:
                self.on_error(e)
            raise

    def parse_sockjs_message(self, raw_message: str) -> Optional[dict]:
        """
        Parse SockJS message format

        SockJS messages format:
        - "o" = open frame
        - "h" = heartbeat
        - "a[...]" = array of messages
        - "c[code,reason]" = close frame
        """
        try:
            if not raw_message:
                return None

            # Open frame
            if raw_message == 'o':
                logger.info("SockJS connection opened")
                return {'type': 'open'}

            # Heartbeat
            if raw_message == 'h':
                logger.debug("SockJS heartbeat received")
                return {'type': 'heartbeat'}

            # Array of messages (most common)
            if raw_message.startswith('a'):
                # Remove 'a' prefix and parse JSON array
                array_str = raw_message[1:]
                messages = json.loads(array_str)

                # Process each message in array
                results = []
                for msg in messages:
                    # Each message might be JSON string
                    try:
                        if isinstance(msg, str):
                            parsed = json.loads(msg)
                            results.append(parsed)
                        else:
                            results.append(msg)
                    except json.JSONDecodeError:
                        results.append({'raw': msg})

                return {'type': 'messages', 'data': results}

            # Close frame
            if raw_message.startswith('c'):
                close_info = json.loads(raw_message[1:])
                logger.warning(f"SockJS close frame: {close_info}")
                return {'type': 'close', 'data': close_info}

            # Unknown frame type
            logger.warning(f"Unknown SockJS frame: {raw_message[:50]}")
            return None

        except Exception as e:
            logger.error(f"Error parsing SockJS message: {e}")
            return None

    async def send_message(self, message: dict):
        """Send message in SockJS format"""
        if self.websocket:
            try:
                # SockJS format: a["message"]
                sockjs_msg = json.dumps([json.dumps(message)])
                await self.websocket.send(sockjs_msg)
                logger.debug(f"Sent: {sockjs_msg[:100]}")
            except Exception as e:
                logger.error(f"Send error: {e}")

    async def subscribe_to_game(self, game_id: str = "CrazyTime0000001"):
        """Subscribe to Crazy Time game updates"""
        subscribe_msg = {
            "id": "sub-1",
            "type": "subscribe",
            "channel": f"game.{game_id}"
        }
        await self.send_message(subscribe_msg)
        logger.info(f"Subscribed to game: {game_id}")

    async def heartbeat(self):
        """Send periodic heartbeat (not always needed for SockJS)"""
        while self.running:
            try:
                await asyncio.sleep(self.heartbeat_interval)
                # SockJS server sends 'h', we usually don't need to send back
            except Exception as e:
                logger.warning(f"Heartbeat error: {e}")
                break

    async def listen(self):
        """Listen for incoming messages"""
        while self.running:
            try:
                raw_message = await self.websocket.recv()
                logger.debug(f"Received: {raw_message[:200]}")

                # Parse SockJS format
                parsed = self.parse_sockjs_message(raw_message)

                if parsed:
                    if parsed['type'] == 'messages':
                        # Process each message
                        for msg in parsed['data']:
                            await self.on_message(msg)
                    elif parsed['type'] == 'open':
                        # Connection opened, subscribe to game
                        await self.subscribe_to_game()
                    elif parsed['type'] == 'heartbeat':
                        # Just acknowledge
                        pass
                    elif parsed['type'] == 'close':
                        logger.warning("Server closed connection")
                        break

            except ConnectionClosed:
                logger.warning("Connection closed")
                break
            except Exception as e:
                logger.error(f"Listen error: {e}")
                if self.on_error:
                    self.on_error(e)
                break

    async def reconnect(self):
        """Reconnect with exponential backoff"""
        while self.running:
            try:
                logger.info(f"Reconnecting in {self.reconnect_delay}s...")
                await asyncio.sleep(self.reconnect_delay)

                await self.connect()

                # Start listeners
                asyncio.create_task(self.listen())
                asyncio.create_task(self.heartbeat())

                break

            except Exception as e:
                logger.error(f"Reconnect failed: {e}")
                self.reconnect_delay = min(
                    self.reconnect_delay * 2,
                    self.max_reconnect_delay
                )

    async def start(self):
        """Start WebSocket connection"""
        await self.connect()

        # Start tasks
        listen_task = asyncio.create_task(self.listen())
        heartbeat_task = asyncio.create_task(self.heartbeat())

        # Wait for tasks
        await asyncio.gather(listen_task, heartbeat_task)

        # Auto-reconnect if disconnected
        if self.running:
            await self.reconnect()

    async def stop(self):
        """Stop WebSocket connection"""
        self.running = False
        if self.websocket:
            await self.websocket.close()
            logger.info("WebSocket closed")


class CrazyTimeSockJSFeed:
    """Crazy Time data feed using SockJS"""

    def __init__(self, callback):
        self.callback = callback
        self.ws_client = None
        self.latest_round = None

    async def on_message(self, data: dict):
        """Handle incoming message"""
        try:
            logger.debug(f"Processing message: {data}")

            # Identify message type
            msg_type = data.get('type') or data.get('msgType')

            if msg_type == 'spinResult' or 'result' in data:
                self.process_spin_result(data)
            elif msg_type == 'gameState':
                self.process_game_state(data)
            elif msg_type == 'bonusRound':
                self.process_bonus_round(data)
            else:
                # Log unknown message for debugging
                logger.debug(f"Unknown message type: {data}")

        except Exception as e:
            logger.error(f"Message processing error: {e}")

    def process_spin_result(self, data: dict):
        """Process spin result"""
        # Extract result (format varies by casino)
        segment = (data.get('segment') or
                   data.get('result') or
                   data.get('outcome') or
                   data.get('winningSegment'))

        if not segment:
            logger.warning(f"No segment found in data: {data}")
            return

        result = {
            'timestamp': datetime.now(),
            'segment': str(segment),
            'multiplier': data.get('multiplier', 1),
            'bonus_triggered': segment in ['COIN', 'PACHINKO', 'CASH_HUNT', 'CRAZY_TIME'],
            'round_id': data.get('roundId') or data.get('id')
        }

        self.latest_round = result
        self.callback(result)
        logger.info(f"🎰 Result: {result['segment']} x{result['multiplier']}")

    def process_game_state(self, data: dict):
        """Process game state update"""
        state = {
            'type': 'game_state',
            'status': data.get('status') or data.get('state'),
            'time_remaining': data.get('timeRemaining') or data.get('timer')
        }
        self.callback(state)

    def process_bonus_round(self, data: dict):
        """Process bonus round data"""
        bonus = {
            'type': 'bonus_round',
            'bonus_type': data.get('bonusType') or data.get('bonus'),
            'multipliers': data.get('multipliers', []),
            'total_win': data.get('totalWin', 0)
        }
        self.callback(bonus)
        logger.info(f"🎉 Bonus: {bonus['bonus_type']}")

    async def start(self, base_url: str):
        """Start data feed"""
        self.ws_client = SockJSWebSocketClient(base_url, self.on_message)
        await self.ws_client.start()

    async def stop(self):
        """Stop data feed"""
        if self.ws_client:
            await self.ws_client.stop()