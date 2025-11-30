"""
Simple Test Server for Browser Extension
Tests if Python server is accessible from browser
"""

from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SimpleHandler(BaseHTTPRequestHandler):

    def log_message(self, format, *args):
        """Custom logging"""
        logger.info(f"{self.address_string()} - {format % args}")

    def do_OPTIONS(self):
        """Handle CORS preflight"""
        logger.info("OPTIONS request received")
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', '*')
        self.send_header('Access-Control-Max-Age', '3600')
        self.end_headers()

    def do_GET(self):
        """Handle GET requests"""
        logger.info(f"GET request: {self.path}")

        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()

        response = {
            'status': 'ok',
            'message': 'Server is running',
            'port': 8765
        }

        self.wfile.write(json.dumps(response).encode())

    def do_POST(self):
        """Handle POST requests"""
        try:
            content_length = int(self.headers.get('Content-Length', 0))

            logger.info(f"POST request: {self.path}, Length: {content_length}")

            if content_length > 0:
                post_data = self.rfile.read(content_length)
                data = json.loads(post_data.decode('utf-8'))

                logger.info(f"Received data type: {data.get('type')}")

                # Print first 100 chars of data
                if 'data' in data:
                    logger.info(f"Data preview: {str(data['data'])[:100]}...")

            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Methods', 'POST, GET, OPTIONS')
            self.end_headers()

            response = {'status': 'ok', 'received': True}
            self.wfile.write(json.dumps(response).encode())

        except Exception as e:
            logger.error(f"Error: {e}")
            self.send_error(500, str(e))


def run_server(port=8765):
    """Run the test server"""

    print("=" * 70)
    print("🧪 Simple Test Server for Browser Extension")
    print("=" * 70)
    print()
    print(f"Starting server on http://localhost:{port}")
    print()
    print("Test URLs:")
    print(f"  GET:  http://localhost:{port}/")
    print(f"  POST: http://localhost:{port}/")
    print()
    print("Browser Test (paste in console):")
    print(f"  fetch('http://localhost:{port}').then(r=>r.json()).then(console.log)")
    print()
    print("Press Ctrl+C to stop")
    print("=" * 70)
    print()

    server = HTTPServer(('localhost', port), SimpleHandler)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n\nShutting down server...")
        server.shutdown()
        print("Server stopped.")


if __name__ == "__main__":
    run_server(8765)