"""
Browser Session Capturer
Captures WebSocket data from your logged-in browser session
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Callable
import websockets
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading

logger = logging.getLogger(__name__)


class BrowserExtensionServer:
    """
    Local server যা browser extension থেকে data receive করে
    এই পদ্ধতিতে আপনাকে login করতে হবে না
    """

    def __init__(self, callback: Callable, port: int = 8765):
        self.callback = callback
        self.port = port
        self.server = None
        self.running = False

    class RequestHandler(BaseHTTPRequestHandler):
        callback = None

        def log_message(self, format, *args):
            """Custom logging"""
            # Log to file or suppress
            pass

        def do_OPTIONS(self):
            """Handle CORS preflight"""
            self.send_response(200)
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Methods', 'POST, GET, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
            self.send_header('Access-Control-Max-Age', '3600')
            self.end_headers()

        def do_GET(self):
            """Handle GET requests (for testing)"""
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            response = {'status': 'ok', 'message': 'Server is running'}
            self.wfile.write(json.dumps(response).encode())

        def do_POST(self):
            """Handle POST request from browser extension"""
            try:
                content_length = int(self.headers.get('Content-Length', 0))

                if content_length == 0:
                    self.send_response(200)
                    self.send_header('Content-type', 'application/json')
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.end_headers()
                    self.wfile.write(b'{"status":"ok"}')
                    return

                post_data = self.rfile.read(content_length)

                # Parse data
                data = json.loads(post_data.decode('utf-8'))

                logger.info(f"Received: {data.get('type', 'unknown')}")

                # Process data
                if self.callback:
                    self.callback(data)

                # Send response
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.send_header('Access-Control-Allow-Methods', 'POST, GET, OPTIONS')
                self.send_header('Access-Control-Allow-Headers', 'Content-Type')
                self.end_headers()
                self.wfile.write(b'{"status":"ok","received":true}')

            except json.JSONDecodeError as e:
                logger.error(f"JSON decode error: {e}")
                self.send_error(400, "Invalid JSON")
            except Exception as e:
                logger.error(f"Error handling request: {e}")
                self.send_error(500, str(e))

    def start(self):
        """Start the server"""
        self.RequestHandler.callback = self.callback

        self.server = HTTPServer(('localhost', self.port), self.RequestHandler)
        self.running = True

        # Run in separate thread
        thread = threading.Thread(target=self.server.serve_forever)
        thread.daemon = True
        thread.start()

        logger.info(f"Browser extension server started on port {self.port}")
        logger.info(f"Install browser extension and it will send data here")

    def stop(self):
        """Stop the server"""
        if self.server:
            self.server.shutdown()
            self.running = False
            logger.info("Server stopped")


class CookieBasedWebSocket:
    """
    WebSocket client যা browser cookies ব্যবহার করে
    আপনার browser থেকে cookies copy করতে হবে
    """

    def __init__(self, url: str, cookies: dict, on_message: Callable):
        self.url = url
        self.cookies = cookies
        self.on_message = on_message
        self.websocket = None
        self.running = False

    def get_cookie_header(self) -> str:
        """Convert cookies dict to header string"""
        return "; ".join([f"{k}={v}" for k, v in self.cookies.items()])

    async def connect(self):
        """Connect with cookies"""
        try:
            # Add cookies to headers
            headers = {
                'Cookie': self.get_cookie_header(),
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Origin': 'https://your-casino-site.com',
                'Referer': 'https://your-casino-site.com/games/crazytime'
            }

            self.websocket = await websockets.connect(
                self.url,
                extra_headers=headers,
                ping_interval=20,
                ping_timeout=10
            )

            logger.info("WebSocket connected with cookies")
            self.running = True

        except Exception as e:
            logger.error(f"Connection failed: {e}")
            raise

    async def listen(self):
        """Listen for messages"""
        while self.running:
            try:
                message = await self.websocket.recv()
                await self.on_message(message)
            except Exception as e:
                logger.error(f"Listen error: {e}")
                break

    async def start(self):
        """Start connection"""
        await self.connect()
        await self.listen()

    async def stop(self):
        """Stop connection"""
        self.running = False
        if self.websocket:
            await self.websocket.close()


def extract_cookies_from_browser():
    """
    Browser থেকে cookies extract করার instruction
    """
    instructions = """
    ============================================
    Browser Cookies Extract করার পদ্ধতি
    ============================================

    Method 1: Manual Copy (সবচেয়ে সহজ)
    -----------------------------------
    1. Casino site এ login করুন
    2. F12 চাপুন (DevTools)
    3. Application/Storage tab যান
    4. Cookies → your-site.com
    5. Important cookies copy করুন:
       - session_id
       - auth_token
       - user_token
       - PHPSESSID (যদি থাকে)

    Method 2: JavaScript Console
    ----------------------------
    Browser console এ run করুন:

    document.cookie.split(';').forEach(c => console.log(c.trim()))

    অথবা সব cookies একসাথে:

    console.log(document.cookie)

    Method 3: Export as JSON
    -----------------------
    console.log(JSON.stringify(
        document.cookie.split(';').reduce((acc, c) => {
            const [key, val] = c.trim().split('=');
            acc[key] = val;
            return acc;
        }, {})
    ))

    ============================================
    """
    return instructions


# Example usage
def example_cookie_based_connection():
    """Example: Using cookies from browser"""

    # আপনার browser থেকে copy করা cookies
    cookies = {
        'session_id': 'abc123xyz789',
        'auth_token': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...',
        'user_id': '12345',
        # আরও cookies যদি দরকার হয়
    }

    async def on_message(data):
        print(f"Received: {data}")

    # WebSocket connection with cookies
    ws_url = "wss://socket.127348393.com/rtmsg/105/999/session/websocket"
    client = CookieBasedWebSocket(ws_url, cookies, on_message)

    asyncio.run(client.start())