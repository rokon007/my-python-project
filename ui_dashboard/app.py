"""
Main PyQt5 Dashboard for Crazy Time Analyzer
"""

from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtChart import *
import sys
from datetime import datetime, timedelta
import asyncio
import qasync
from typing import Dict, List

from data_feeds.rounds_buffer import RoundsBuffer
from analysis.probability_model import CrazyTimeProbabilityModel
from storage.sqlite_db import DatabaseManager
import logging

logger = logging.getLogger(__name__)


class WheelWidget(QWidget):
    """Crazy Time Wheel Visualization"""

    def __init__(self):
        super().__init__()
        self.segments = ['1', '2', '5', '10', 'COIN', 'PACHINKO', 'CASH_HUNT', 'CRAZY_TIME']
        self.segment_colors = {
            '1': QColor(52, 152, 219),
            '2': QColor(155, 89, 182),
            '5': QColor(241, 196, 15),
            '10': QColor(230, 126, 34),
            'COIN': QColor(231, 76, 60),
            'PACHINKO': QColor(46, 204, 113),
            'CASH_HUNT': QColor(26, 188, 156),
            'CRAZY_TIME': QColor(231, 76, 60)
        }
        self.rotation_angle = 0
        self.spinning = False
        self.setMinimumSize(400, 400)

        # Animation timer
        self.timer = QTimer()
        self.timer.timeout.connect(self.animate_spin)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        center_x = self.width() // 2
        center_y = self.height() // 2
        radius = min(center_x, center_y) - 20

        # Draw wheel
        painter.save()
        painter.translate(center_x, center_y)
        painter.rotate(self.rotation_angle)

        # Theoretical segment distribution (simplified)
        angles = [21, 13, 7, 4, 4, 2, 2, 1]  # Number of segments per type
        total_segments = sum(angles)
        current_angle = 0

        for i, (seg, count) in enumerate(zip(self.segments, angles)):
            span_angle = (count / total_segments) * 360
            painter.setBrush(self.segment_colors[seg])
            painter.setPen(QPen(Qt.white, 2))
            painter.drawPie(-radius, -radius, radius * 2, radius * 2,
                            int(current_angle * 16), int(span_angle * 16))

            # Draw text
            text_angle = current_angle + span_angle / 2
            text_radius = radius * 0.7
            text_x = text_radius * __import__('math').cos(__import__('math').radians(text_angle))
            text_y = text_radius * __import__('math').sin(__import__('math').radians(text_angle))

            painter.save()
            painter.translate(text_x, text_y)
            painter.rotate(text_angle + 90)
            painter.setPen(Qt.white)
            painter.setFont(QFont('Arial', 10, QFont.Bold))
            painter.drawText(-20, 5, seg)
            painter.restore()

            current_angle += span_angle

        painter.restore()

        # Draw pointer
        pointer_path = QPainterPath()
        pointer_path.moveTo(center_x, center_y - radius - 30)
        pointer_path.lineTo(center_x - 15, center_y - radius - 10)
        pointer_path.lineTo(center_x + 15, center_y - radius - 10)
        pointer_path.closeSubpath()

        painter.setBrush(QColor(231, 76, 60))
        painter.setPen(QPen(Qt.black, 2))
        painter.drawPath(pointer_path)

        # Draw center circle
        painter.setBrush(QColor(44, 62, 80))
        painter.drawEllipse(center_x - 30, center_y - 30, 60, 60)

    def spin_wheel(self, target_segment: str = None):
        """Animate wheel spin"""
        if not self.spinning:
            self.spinning = True
            self.target_rotation = 360 * 5 + (QRandomGenerator.global_().bounded(360))
            self.spin_speed = 20
            self.timer.start(16)  # ~60 FPS

    def animate_spin(self):
        """Animation step"""
        self.rotation_angle += self.spin_speed
        self.spin_speed *= 0.98  # Deceleration

        if self.spin_speed < 0.5:
            self.timer.stop()
            self.spinning = False
            self.rotation_angle = self.rotation_angle % 360

        self.update()


class StatsWidget(QWidget):
    """Statistics Display Widget"""

    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()

        # Title
        title = QLabel("📊 Live Statistics")
        title.setFont(QFont('Arial', 14, QFont.Bold))
        layout.addWidget(title)

        # Stats grid
        self.stats_grid = QGridLayout()

        self.stat_labels = {}
        segments = ['1', '2', '5', '10', 'COIN', 'PACHINKO', 'CASH_HUNT', 'CRAZY_TIME']

        for i, seg in enumerate(segments):
            label = QLabel(f"{seg}:")
            label.setFont(QFont('Arial', 10, QFont.Bold))
            value = QLabel("0%")
            value.setFont(QFont('Arial', 10))

            self.stats_grid.addWidget(label, i, 0)
            self.stats_grid.addWidget(value, i, 1)
            self.stat_labels[seg] = value

        layout.addLayout(self.stats_grid)
        layout.addStretch()
        self.setLayout(layout)

    def update_stats(self, stats: Dict):
        """Update statistics display"""
        for seg, value in stats.items():
            if seg in self.stat_labels:
                self.stat_labels[seg].setText(f"{value:.1f}%")


class PredictionWidget(QWidget):
    """ML Prediction Display"""

    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()

        title = QLabel("🤖 ML Predictions")
        title.setFont(QFont('Arial', 14, QFont.Bold))
        layout.addWidget(title)

        # Prediction display
        self.pred_table = QTableWidget(8, 2)
        self.pred_table.setHorizontalHeaderLabels(['Segment', 'Probability'])
        self.pred_table.horizontalHeader().setStretchLastSection(True)
        self.pred_table.setEditTriggers(QTableWidget.NoEditTriggers)

        layout.addWidget(self.pred_table)
        self.setLayout(layout)

    def update_predictions(self, predictions: Dict):
        """Update prediction display"""
        sorted_preds = sorted(predictions.items(), key=lambda x: x[1], reverse=True)

        for i, (seg, prob) in enumerate(sorted_preds[:8]):
            self.pred_table.setItem(i, 0, QTableWidgetItem(seg))
            self.pred_table.setItem(i, 1, QTableWidgetItem(f"{prob * 100:.2f}%"))

            # Color code by probability
            if prob > 0.20:
                color = QColor(46, 204, 113)
            elif prob > 0.10:
                color = QColor(241, 196, 15)
            else:
                color = QColor(189, 195, 199)

            for col in range(2):
                item = self.pred_table.item(i, col)
                if item:
                    item.setBackground(color)


class HistoryWidget(QWidget):
    """Recent Results History"""

    def __init__(self):
        super().__init__()
        self.max_history = 20
        self.history = []
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()

        title = QLabel("📜 Recent Results")
        title.setFont(QFont('Arial', 14, QFont.Bold))
        layout.addWidget(title)

        # History display
        self.history_layout = QHBoxLayout()
        layout.addLayout(self.history_layout)

        layout.addStretch()
        self.setLayout(layout)

    def add_result(self, segment: str):
        """Add new result to history"""
        self.history.insert(0, segment)
        if len(self.history) > self.max_history:
            self.history.pop()

        self.refresh_display()

    def refresh_display(self):
        """Refresh history display"""
        # Clear existing
        for i in reversed(range(self.history_layout.count())):
            self.history_layout.itemAt(i).widget().setParent(None)

        # Add labels
        for seg in self.history:
            label = QLabel(seg)
            label.setFixedSize(40, 40)
            label.setAlignment(Qt.AlignCenter)
            label.setStyleSheet(f"""
                background-color: {self.get_segment_color(seg)};
                color: white;
                border-radius: 20px;
                font-weight: bold;
            """)
            self.history_layout.addWidget(label)

    def get_segment_color(self, segment: str) -> str:
        colors = {
            '1': '#3498db', '2': '#9b59b6', '5': '#f1c40f', '10': '#e67e22',
            'COIN': '#e74c3c', 'PACHINKO': '#2ecc71',
            'CASH_HUNT': '#1abc9c', 'CRAZY_TIME': '#e74c3c'
        }
        return colors.get(segment, '#95a5a6')


class CrazyTimeMainWindow(QMainWindow):
    """Main Application Window"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Crazy Time Analyzer Bot v1.0   Develop by ROKON")
        self.setGeometry(100, 100, 1400, 900)

        # Initialize components
        self.rounds_buffer = RoundsBuffer()
        self.ml_model = CrazyTimeProbabilityModel()
        self.db = DatabaseManager()

        # Load historical data
        self.load_historical_data()

        # Setup UI
        self.init_ui()

        # Setup update timer
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_displays)
        self.update_timer.start(1000)

        # Apply dark theme
        self.apply_dark_theme()

    def init_ui(self):
        """Initialize UI components"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)

        # Top bar
        top_bar = self.create_top_bar()
        main_layout.addWidget(top_bar)

        # Content area
        content_layout = QHBoxLayout()

        # Left panel - Wheel
        left_panel = QVBoxLayout()
        self.wheel_widget = WheelWidget()
        left_panel.addWidget(self.wheel_widget)

        # History
        self.history_widget = HistoryWidget()
        left_panel.addWidget(self.history_widget)

        content_layout.addLayout(left_panel, 2)

        # Middle panel - Stats
        self.stats_widget = StatsWidget()
        content_layout.addWidget(self.stats_widget, 1)

        # Right panel - Predictions
        self.prediction_widget = PredictionWidget()
        content_layout.addWidget(self.prediction_widget, 1)

        main_layout.addLayout(content_layout)

        # Status bar
        self.statusBar().showMessage('Ready')

    def create_top_bar(self) -> QWidget:
        """Create top control bar"""
        widget = QWidget()
        layout = QHBoxLayout(widget)

        # Logo/Title
        title = QLabel("🎰 Crazy Time Analyzer")
        title.setFont(QFont('Arial', 16, QFont.Bold))
        layout.addWidget(title)

        layout.addStretch()

        # Controls
        self.start_btn = QPushButton("▶ Start")
        self.start_btn.clicked.connect(self.toggle_monitoring)
        layout.addWidget(self.start_btn)

        self.settings_btn = QPushButton("⚙ Settings")
        self.settings_btn.clicked.connect(self.show_settings)
        layout.addWidget(self.settings_btn)

        return widget

    def load_historical_data(self):
        """Load historical data from database"""
        try:
            rounds = self.db.get_recent_rounds(500)
            for round_data in reversed(rounds):
                self.rounds_buffer.add_round(round_data)

            # Train ML model
            if len(rounds) >= 50:
                self.ml_model.train(rounds)
                logger.info("ML model trained with historical data")
        except Exception as e:
            logger.error(f"Failed to load historical data: {e}")

    def toggle_monitoring(self):
        """Toggle start/stop monitoring"""
        if self.start_btn.text() == "▶ Start":
            self.start_btn.setText("⏸ Stop")
            self.statusBar().showMessage('Monitoring...')
            # TODO: Start data feed
        else:
            self.start_btn.setText("▶ Start")
            self.statusBar().showMessage('Stopped')

    def show_settings(self):
        """Show settings dialog"""
        dialog = QDialog(self)
        dialog.setWindowTitle("Settings")
        dialog.setMinimumSize(400, 300)

        layout = QVBoxLayout(dialog)

        # WebSocket URL
        layout.addWidget(QLabel("WebSocket URL:"))
        ws_input = QLineEdit()
        layout.addWidget(ws_input)

        # API URL
        layout.addWidget(QLabel("API URL:"))
        api_input = QLineEdit()
        layout.addWidget(api_input)

        # Save button
        save_btn = QPushButton("Save")
        save_btn.clicked.connect(dialog.accept)
        layout.addWidget(save_btn)

        dialog.exec_()

    def update_displays(self):
        """Update all display widgets"""
        # Update statistics
        stats = self.rounds_buffer.get_segment_frequency()
        self.stats_widget.update_stats(stats)

        # Update predictions
        recent_sequence = self.rounds_buffer.get_last_n_segments(20)
        if len(recent_sequence) >= 10:
            predictions = self.ml_model.predict_probabilities(recent_sequence)
            self.prediction_widget.update_predictions(predictions)

    def apply_dark_theme(self):
        """Apply dark theme to application"""
        self.setStyleSheet("""
            QMainWindow {
                background-color: #2C3E50;
            }
            QWidget {
                background-color: #34495E;
                color: #ECF0F1;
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
            QLabel {
                color: #ECF0F1;
            }
            QTableWidget {
                background-color: #2C3E50;
                gridline-color: #34495E;
            }
        """)