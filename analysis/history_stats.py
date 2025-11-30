"""
Historical Statistics Calculator
Comprehensive stats from game history
"""

import logging
from typing import List, Dict
from datetime import datetime, timedelta
from collections import Counter

logger = logging.getLogger(__name__)


class HistoryStats:
    def __init__(self):
        self.segments = ['1', '2', '5', '10', 'COIN', 'PACHINKO', 'CASH_HUNT', 'CRAZY_TIME']

    def calculate_hourly_stats(self, rounds: List[Dict]) -> Dict:
        """Calculate stats by hour"""
        hourly = {str(i).zfill(2): [] for i in range(24)}

        for round_data in rounds:
            timestamp = round_data.get('timestamp')
            if timestamp:
                if isinstance(timestamp, str):
                    timestamp = datetime.fromisoformat(timestamp)
                hour = timestamp.strftime('%H')
                hourly[hour].append(round_data['segment'])

        # Calculate frequency per hour
        hourly_stats = {}
        for hour, segments in hourly.items():
            if segments:
                counter = Counter(segments)
                hourly_stats[hour] = {
                    'total': len(segments),
                    'distribution': dict(counter)
                }

        return hourly_stats

    def calculate_daily_stats(self, rounds: List[Dict], days: int = 7) -> Dict:
        """Calculate stats for last N days"""
        cutoff = datetime.now() - timedelta(days=days)

        daily_rounds = [
            r for r in rounds
            if r.get('timestamp') and
               (isinstance(r['timestamp'], datetime) and r['timestamp'] > cutoff or
                isinstance(r['timestamp'], str) and datetime.fromisoformat(r['timestamp']) > cutoff)
        ]

        return self.calculate_basic_stats(daily_rounds)

    def calculate_basic_stats(self, rounds: List[Dict]) -> Dict:
        """Calculate basic statistics"""
        if not rounds:
            return {}

        total = len(rounds)
        segment_counts = Counter(r['segment'] for r in rounds)

        stats = {
            'total_rounds': total,
            'segment_distribution': {
                seg: {
                    'count': segment_counts.get(seg, 0),
                    'percentage': (segment_counts.get(seg, 0) / total) * 100
                }
                for seg in self.segments
            },
            'most_common': segment_counts.most_common(3),
            'least_common': segment_counts.most_common()[-3:] if len(segment_counts) >= 3 else [],
        }

        # Bonus stats
        bonus_segments = ['COIN', 'PACHINKO', 'CASH_HUNT', 'CRAZY_TIME']
        bonus_count = sum(segment_counts.get(seg, 0) for seg in bonus_segments)
        stats['bonus_frequency'] = (bonus_count / total) * 100 if total > 0 else 0

        return stats

    def calculate_winning_streaks(self, rounds: List[Dict]) -> Dict:
        """Calculate winning streaks for each segment"""
        streaks = {seg: {'current': 0, 'longest': 0, 'all': []} for seg in self.segments}

        for round_data in rounds:
            segment = round_data['segment']

            # Update current streak
            streaks[segment]['current'] += 1

            # Reset other segments
            for seg in self.segments:
                if seg != segment:
                    if streaks[seg]['current'] > 0:
                        streaks[seg]['all'].append(streaks[seg]['current'])
                        streaks[seg]['longest'] = max(streaks[seg]['longest'], streaks[seg]['current'])
                    streaks[seg]['current'] = 0

        # Final update
        for seg in self.segments:
            if streaks[seg]['current'] > 0:
                streaks[seg]['all'].append(streaks[seg]['current'])
                streaks[seg]['longest'] = max(streaks[seg]['longest'], streaks[seg]['current'])

        return streaks

    def calculate_roi(self, rounds: List[Dict], bet_amount: float = 10) -> Dict:
        """Calculate theoretical ROI"""
        # Theoretical payouts
        payouts = {
            '1': 1, '2': 2, '5': 5, '10': 10,
            'COIN': 5, 'PACHINKO': 10,
            'CASH_HUNT': 15, 'CRAZY_TIME': 25
        }

        total_bet = len(rounds) * bet_amount
        total_return = sum(payouts.get(r['segment'], 0) * bet_amount for r in rounds)

        roi = ((total_return - total_bet) / total_bet) * 100 if total_bet > 0 else 0

        return {
            'total_bet': total_bet,
            'total_return': total_return,
            'profit_loss': total_return - total_bet,
            'roi_percentage': roi
        }

    def get_comprehensive_report(self, rounds: List[Dict]) -> Dict:
        """Generate comprehensive statistics report"""
        return {
            'basic_stats': self.calculate_basic_stats(rounds),
            'daily_stats': self.calculate_daily_stats(rounds, days=7),
            'streaks': self.calculate_winning_streaks(rounds),
            'roi': self.calculate_roi(rounds),
            'hourly': self.calculate_hourly_stats(rounds)
        }