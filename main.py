"""
Crazy Time Analyzer Bot - Main with GUI
Includes both browser server and PyQt5 GUI
"""

import sys
import os
import logging
import asyncio
from pathlib import Path
from datetime import datetime

# Setup environment
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Create necessary folders
os.makedirs('logs', exist_ok=True)
os.makedirs('data', exist_ok=True)
os.makedirs('models', exist_ok=True)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/crazytime_bot.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# Import PyQt5
from PyQt5.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout
from PyQt5.QtWidgets import QLabel, QPushButton, QTextEdit, QGroupBox, QGridLayout
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QObject
from PyQt5.QtGui import QFont

# Import components
from browser_session_capturer import BrowserExtensionServer
from storage.sqlite_db import DatabaseManager
from data_feeds.rounds_buffer import RoundsBuffer
from analysis.probability_model import CrazyTimeProbabilityModel


class DataProcessor(QObject):
    """Processes data from browser extension"""

    # Signals for thread-safe GUI updates
    new_round = pyqtSignal(dict)
    websocket_connected = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.db = DatabaseManager()
        self.buffer = RoundsBuffer(max_size=1000)
        self.ml_model = CrazyTimeProbabilityModel()
        self.server = None

        # Initialize
        self.db.create_tables()
        self.load_historical_data()

    def load_historical_data(self):
        """Load historical data"""
        try:
            rounds = self.db.get_recent_rounds(500)
            for round_data in reversed(rounds):
                self.buffer.add_round(round_data)

            if len(rounds) >= 50:
                self.ml_model.train(rounds)

            logger.info(f"Loaded {len(rounds)} historical rounds")
        except Exception as e:
            logger.error(f"Failed to load historical data: {e}")

    def on_browser_data(self, data):
        """Callback when browser sends data"""
        try:
            data_type = data.get('type')

            if data_type == 'websocket_message':
                self.process_websocket_message(data)
            elif data_type == 'websocket_open':
                url = data.get('url', 'unknown')
                logger.info(f"WebSocket connected: {url}")
                self.websocket_connected.emit(url)
            elif data_type == 'websocket_close':
                logger.info("WebSocket closed")

        except Exception as e:
            logger.error(f"Error processing browser data: {e}")

    def process_websocket_message(self, data):
        """Process WebSocket message"""
        try:
            import json
            raw_message = data.get('data', '')

            # Parse SockJS format
            if raw_message.startswith('a['):
                messages = json.loads(raw_message[1:])
                for msg in messages:
                    self.parse_game_message(msg)
            else:
                self.parse_game_message(raw_message)

        except Exception as e:
            logger.error(f"Error processing message: {e}")

    def parse_game_message(self, message):
        """Parse game message"""
        try:
            import json

            if isinstance(message, str):
                try:
                    message = json.loads(message)
                except:
                    return

            if isinstance(message, dict):
                segment = (message.get('segment') or
                          message.get('result') or
                          message.get('outcome'))

                if segment:
                    round_data = {
                        'timestamp': datetime.now(),
                        'segment': str(segment),
                        'multiplier': message.get('multiplier', 1),
                        'bonus_triggered': segment in ['COIN', 'PACHINKO', 'CASH_HUNT', 'CRAZY_TIME'],
                        'round_id': message.get('roundId') or message.get('id')
                    }

                    self.buffer.add_round(round_data)
                    self.db.insert_round(round_data)

                    logger.info(f"🎰 Result: {segment} x{round_data['multiplier']}")

                    # Emit signal for GUI update
                    self.new_round.emit(round_data)

        except Exception as e:
            logger.error(f"Error parsing message: {e}")

    def start_server(self, port=8765):
        """Start browser extension server"""
        try:
            self.server = BrowserExtensionServer(self.on_browser_data, port=port)
            self.server.start()
            logger.info(f"✅ Server started on port {port}")
            return True
        except Exception as e:
            logger.error(f"Failed to start server: {e}")
            return False

    def stop_server(self):
        """Stop server"""
        if self.server:
            self.server.stop()


class MainWindow(QMainWindow):
    """Main application window"""

    def __init__(self):
        super().__init__()
        self.processor = DataProcessor()
        self.init_ui()
        self.start_backend()

    def init_ui(self):
        """Initialize UI"""
        self.setWindowTitle("🎰 Crazy Time Analyzer")
        self.setGeometry(100, 100, 900, 600)

        # Central widget
        central = QWidget()
        self.setCentralWidget(central)

        # Main layout
        layout = QVBoxLayout(central)

        # Title
        title = QLabel("🎰 Crazy Time Analyzer")
        title.setFont(QFont('Arial', 18, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        # Status section
        status_group = QGroupBox("📊 Status")
        status_layout = QGridLayout()

        self.server_status = QLabel("⏸ Server: Starting...")
        self.websocket_status = QLabel("⏸ WebSocket: Waiting...")
        self.extension_status = QLabel("⏸ Extension: Not Connected")

        status_layout.addWidget(self.server_status, 0, 0)
        status_layout.addWidget(self.websocket_status, 0, 1)
        status_layout.addWidget(self.extension_status, 0, 2)

        status_group.setLayout(status_layout)
        layout.addWidget(status_group)

        # Recent results
        results_group = QGroupBox("📜 Recent Results")
        results_layout = QVBoxLayout()

        self.results_text = QTextEdit()
        self.results_text.setReadOnly(True)
        self.results_text.setMaximumHeight(150)

        results_layout.addWidget(self.results_text)
        results_group.setLayout(results_layout)
        layout.addWidget(results_group)

        # Statistics
        stats_group = QGroupBox("📈 Statistics")
        stats_layout = QGridLayout()

        self.total_rounds_label = QLabel("Total Rounds: 0")
        self.bonus_count_label = QLabel("Bonuses: 0")
        self.last_segment_label = QLabel("Last: -")

        stats_layout.addWidget(self.total_rounds_label, 0, 0)
        stats_layout.addWidget(self.bonus_count_label, 0, 1)
        stats_layout.addWidget(self.last_segment_label, 0, 2)

        stats_group.setLayout(stats_layout)
        layout.addWidget(stats_group)

        # Log output
        log_group = QGroupBox("📋 Logs")
        log_layout = QVBoxLayout()

        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(200)

        log_layout.addWidget(self.log_text)
        log_group.setLayout(log_layout)
        layout.addWidget(log_group)

        # Buttons
        button_layout = QHBoxLayout()

        self.clear_btn = QPushButton("🗑️ Clear Logs")
        self.clear_btn.clicked.connect(self.clear_logs)

        self.test_btn = QPushButton("🧪 Test Connection")
        self.test_btn.clicked.connect(self.test_connection)

        button_layout.addWidget(self.clear_btn)
        button_layout.addWidget(self.test_btn)
        button_layout.addStretch()

        layout.addLayout(button_layout)

        # Apply dark theme
        self.setStyleSheet("""
            QMainWindow {
                background-color: #2C3E50;
            }
            QWidget {
                background-color: #34495E;
                color: #ECF0F1;
            }
            QGroupBox {
                border: 2px solid #3498DB;
                border-radius: 5px;
                margin-top: 10px;
                font-weight: bold;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
            QPushButton {
                background-color: #3498DB;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2980B9;
            }
            QTextEdit {
                background-color: #2C3E50;
                border: 1px solid #3498DB;
                border-radius: 3px;
            }
        """)

        # Connect signals
        self.processor.new_round.connect(self.on_new_round)
        self.processor.websocket_connected.connect(self.on_websocket_connected)

    def start_backend(self):
        """Start backend server"""
        if self.processor.start_server(port=8765):
            self.server_status.setText("✅ Server: Running on port 8765")
            self.add_log("✅ Server started successfully")
            self.add_log("📍 Listening on http://localhost:8765")
            self.add_log("🌐 Open casino site in browser with extension")
        else:
            self.server_status.setText("❌ Server: Failed to start")
            self.add_log("❌ Failed to start server")

    def on_new_round(self, round_data):
        """Handle new round"""
        segment = round_data['segment']
        multiplier = round_data['multiplier']

        # Update status
        self.extension_status.setText("✅ Extension: Connected")

        # Update last segment
        self.last_segment_label.setText(f"Last: {segment} x{multiplier}")

        # Update statistics
        stats = self.processor.buffer.get_statistics()
        self.total_rounds_label.setText(f"Total Rounds: {stats['total_rounds']}")

        bonus_count = sum(
            stats['segment_counts'].get(seg, 0)
            for seg in ['COIN', 'PACHINKO', 'CASH_HUNT', 'CRAZY_TIME']
        )
        self.bonus_count_label.setText(f"Bonuses: {bonus_count}")

        # Add to results
        result_text = f"🎰 {segment} x{multiplier}"
        if round_data['bonus_triggered']:
            result_text += " 🎉 BONUS!"

        self.results_text.append(result_text)

        # Add to log
        self.add_log(f"Result: {segment} x{multiplier}")

    def on_websocket_connected(self, url):
        """Handle WebSocket connection"""
        self.websocket_status.setText("✅ WebSocket: Connected")
        self.add_log(f"🔌 WebSocket connected: {url[:50]}...")

    def add_log(self, message):
        """Add log message"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.append(f"[{timestamp}] {message}")

    def clear_logs(self):
        """Clear log display"""
        self.log_text.clear()
        self.results_text.clear()

    def test_connection(self):
        """Test connection to localhost:8765"""
        try:
            import urllib.request
            response = urllib.request.urlopen('http://localhost:8765', timeout=2)
            data = response.read()
            self.add_log("✅ Test connection successful")
        except Exception as e:
            self.add_log(f"❌ Test connection failed: {e}")

    def closeEvent(self, event):
        """Handle window close"""
        self.processor.stop_server()
        self.processor.db.close()
        event.accept()


def main():
    """Main entry point"""
    app = QApplication(sys.argv)
    app.setApplicationName("Crazy Time Analyzer")

    window = MainWindow()
    window.show()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()