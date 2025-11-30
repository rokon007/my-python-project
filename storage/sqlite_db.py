"""
SQLite Database Manager for Crazy Time Data
"""

import sqlite3
import logging
from datetime import datetime
from typing import List, Dict, Optional
from pathlib import Path
import json

logger = logging.getLogger(__name__)


class DatabaseManager:
    def __init__(self, db_path: str = 'data/crazytime.db'):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = None
        self.connect()

    def connect(self):
        """Connect to database"""
        try:
            self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
            self.conn.row_factory = sqlite3.Row
            logger.info(f"Connected to database: {self.db_path}")
        except Exception as e:
            logger.error(f"Database connection failed: {e}")
            raise

    def create_tables(self):
        """Create necessary tables"""
        cursor = self.conn.cursor()

        # Rounds table
        cursor.execute('''
                       CREATE TABLE IF NOT EXISTS rounds
                       (
                           id
                           INTEGER
                           PRIMARY
                           KEY
                           AUTOINCREMENT,
                           round_id
                           TEXT
                           UNIQUE,
                           segment
                           TEXT
                           NOT
                           NULL,
                           multiplier
                           INTEGER
                           DEFAULT
                           1,
                           bonus_triggered
                           BOOLEAN
                           DEFAULT
                           0,
                           timestamp
                           DATETIME
                           NOT
                           NULL,
                           raw_data
                           TEXT
                       )
                       ''')

        # Statistics table
        cursor.execute('''
                       CREATE TABLE IF NOT EXISTS statistics
                       (
                           id
                           INTEGER
                           PRIMARY
                           KEY
                           AUTOINCREMENT,
                           date
                           DATE
                           NOT
                           NULL,
                           total_rounds
                           INTEGER,
                           segment_counts
                           TEXT,
                           bonus_count
                           INTEGER,
                           average_bonus_gap
                           REAL,
                           timestamp
                           DATETIME
                           DEFAULT
                           CURRENT_TIMESTAMP
                       )
                       ''')

        # Predictions table
        cursor.execute('''
                       CREATE TABLE IF NOT EXISTS predictions
                       (
                           id
                           INTEGER
                           PRIMARY
                           KEY
                           AUTOINCREMENT,
                           predicted_segment
                           TEXT,
                           actual_segment
                           TEXT,
                           confidence
                           REAL,
                           correct
                           BOOLEAN,
                           timestamp
                           DATETIME
                           DEFAULT
                           CURRENT_TIMESTAMP
                       )
                       ''')

        # Bonuses table
        cursor.execute('''
                       CREATE TABLE IF NOT EXISTS bonuses
                       (
                           id
                           INTEGER
                           PRIMARY
                           KEY
                           AUTOINCREMENT,
                           round_id
                           TEXT,
                           bonus_type
                           TEXT,
                           multipliers
                           TEXT,
                           total_win
                           REAL,
                           timestamp
                           DATETIME
                           NOT
                           NULL
                       )
                       ''')

        # Create indexes
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_rounds_timestamp ON rounds(timestamp)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_rounds_segment ON rounds(segment)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_bonuses_type ON bonuses(bonus_type)')

        self.conn.commit()
        logger.info("Database tables created")

    def insert_round(self, round_data: Dict) -> bool:
        """Insert new round"""
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                           INSERT
                           OR IGNORE INTO rounds 
                (round_id, segment, multiplier, bonus_triggered, timestamp, raw_data)
                VALUES (?, ?, ?, ?, ?, ?)
                           ''', (
                               round_data.get('round_id'),
                               round_data['segment'],
                               round_data.get('multiplier', 1),
                               round_data.get('bonus_triggered', False),
                               round_data.get('timestamp', datetime.now()),
                               json.dumps(round_data.get('raw_data', {}))
                           ))
            self.conn.commit()
            return True
        except Exception as e:
            logger.error(f"Insert round error: {e}")
            return False

    def get_recent_rounds(self, limit: int = 100) -> List[Dict]:
        """Get recent rounds"""
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                           SELECT *
                           FROM rounds
                           ORDER BY timestamp DESC
                               LIMIT ?
                           ''', (limit,))

            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"Get rounds error: {e}")
            return []

    def get_rounds_by_date(self, start_date: datetime, end_date: datetime) -> List[Dict]:
        """Get rounds within date range"""
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                           SELECT *
                           FROM rounds
                           WHERE timestamp BETWEEN ? AND ?
                           ORDER BY timestamp DESC
                           ''', (start_date, end_date))

            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"Get rounds by date error: {e}")
            return []

    def get_segment_statistics(self, days: int = 7) -> Dict:
        """Get segment statistics"""
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                           SELECT segment,
                                  COUNT(*) as count,
                    AVG(multiplier) as avg_multiplier
                           FROM rounds
                           WHERE timestamp >= datetime('now', '-' || ? || ' days')
                           GROUP BY segment
                           ''', (days,))

            rows = cursor.fetchall()
            return {row['segment']: dict(row) for row in rows}
        except Exception as e:
            logger.error(f"Get statistics error: {e}")
            return {}

    def insert_bonus(self, bonus_data: Dict) -> bool:
        """Insert bonus round data"""
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                           INSERT INTO bonuses
                               (round_id, bonus_type, multipliers, total_win, timestamp)
                           VALUES (?, ?, ?, ?, ?)
                           ''', (
                               bonus_data.get('round_id'),
                               bonus_data['bonus_type'],
                               json.dumps(bonus_data.get('multipliers', [])),
                               bonus_data.get('total_win', 0),
                               bonus_data.get('timestamp', datetime.now())
                           ))
            self.conn.commit()
            return True
        except Exception as e:
            logger.error(f"Insert bonus error: {e}")
            return False

    def get_bonus_history(self, bonus_type: str = None, limit: int = 50) -> List[Dict]:
        """Get bonus history"""
        try:
            cursor = self.conn.cursor()
            if bonus_type:
                cursor.execute('''
                               SELECT *
                               FROM bonuses
                               WHERE bonus_type = ?
                               ORDER BY timestamp DESC
                                   LIMIT ?
                               ''', (bonus_type, limit))
            else:
                cursor.execute('''
                               SELECT *
                               FROM bonuses
                               ORDER BY timestamp DESC
                                   LIMIT ?
                               ''', (limit,))

            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"Get bonus history error: {e}")
            return []

    def save_prediction(self, predicted: str, actual: str, confidence: float) -> bool:
        """Save prediction result"""
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                           INSERT INTO predictions
                               (predicted_segment, actual_segment, confidence, correct)
                           VALUES (?, ?, ?, ?)
                           ''', (predicted, actual, confidence, predicted == actual))
            self.conn.commit()
            return True
        except Exception as e:
            logger.error(f"Save prediction error: {e}")
            return False

    def get_prediction_accuracy(self, days: int = 7) -> float:
        """Calculate prediction accuracy"""
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                           SELECT COUNT(*)                                     as total,
                                  SUM(CASE WHEN correct = 1 THEN 1 ELSE 0 END) as correct_count
                           FROM predictions
                           WHERE timestamp >= datetime('now', '-' || ? || ' days')
                           ''', (days,))

            row = cursor.fetchone()
            if row['total'] > 0:
                return (row['correct_count'] / row['total']) * 100
            return 0.0
        except Exception as e:
            logger.error(f"Get accuracy error: {e}")
            return 0.0

    def cleanup_old_data(self, days: int = 30):
        """Remove old data to save space"""
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                           DELETE
                           FROM rounds
                           WHERE timestamp < datetime('now', '-' || ? || ' days')
                           ''', (days,))
            cursor.execute('''
                           DELETE
                           FROM predictions
                           WHERE timestamp < datetime('now', '-' || ? || ' days')
                           ''', (days,))
            self.conn.commit()
            logger.info(f"Cleaned up data older than {days} days")
        except Exception as e:
            logger.error(f"Cleanup error: {e}")

    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
            logger.info("Database connection closed")