"""
Bonus Round Tracker and Analyzer
Tracks bonus occurrences and patterns
"""

import logging
from typing import List, Dict
from datetime import datetime
from collections import defaultdict

logger = logging.getLogger(__name__)


class BonusTracker:
    def __init__(self):
        self.bonus_types = ['COIN', 'PACHINKO', 'CASH_HUNT', 'CRAZY_TIME']
        self.bonus_history = []
        self.bonus_stats = defaultdict(lambda: {'count': 0, 'multipliers': [], 'wins': []})

    def track_bonus(self, bonus_data: Dict):
        """Track bonus occurrence"""
        try:
            bonus_type = bonus_data.get('bonus_type')
            if bonus_type not in self.bonus_types:
                return

            # Add to history
            self.bonus_history.append({
                'timestamp': datetime.now(),
                'type': bonus_type,
                'multipliers': bonus_data.get('multipliers', []),
                'total_win': bonus_data.get('total_win', 0),
                'round_id': bonus_data.get('round_id')
            })

            # Update stats
            self.bonus_stats[bonus_type]['count'] += 1
            self.bonus_stats[bonus_type]['multipliers'].extend(
                bonus_data.get('multipliers', [])
            )
            self.bonus_stats[bonus_type]['wins'].append(
                bonus_data.get('total_win', 0)
            )

            logger.info(f"Bonus tracked: {bonus_type}")

        except Exception as e:
            logger.error(f"Error tracking bonus: {e}")

    def get_bonus_frequency(self) -> Dict:
        """Calculate bonus frequency"""
        total_bonuses = sum(stats['count'] for stats in self.bonus_stats.values())

        if total_bonuses == 0:
            return {bonus: 0.0 for bonus in self.bonus_types}

        return {
            bonus: (self.bonus_stats[bonus]['count'] / total_bonuses) * 100
            for bonus in self.bonus_types
        }

    def get_average_multipliers(self) -> Dict:
        """Get average multipliers per bonus type"""
        return {
            bonus: sum(stats['multipliers']) / len(stats['multipliers'])
            if stats['multipliers'] else 0
            for bonus, stats in self.bonus_stats.items()
        }

    def get_recent_bonuses(self, count: int = 10) -> List[Dict]:
        """Get recent bonus occurrences"""
        return self.bonus_history[-count:]

    def get_bonus_gaps(self, rounds: List[Dict]) -> Dict:
        """Calculate gaps between each bonus type"""
        gaps = {bonus: [] for bonus in self.bonus_types}
        last_occurrence = {bonus: -1 for bonus in self.bonus_types}

        for i, round_data in enumerate(rounds):
            segment = round_data.get('segment')

            if segment in self.bonus_types:
                # Calculate gap
                if last_occurrence[segment] != -1:
                    gap = i - last_occurrence[segment]
                    gaps[segment].append(gap)

                last_occurrence[segment] = i

        return gaps

    def predict_next_bonus(self, rounds: List[Dict]) -> Dict:
        """Predict which bonus is most likely next"""
        gaps = self.get_bonus_gaps(rounds)

        # Calculate average gaps
        avg_gaps = {}
        for bonus, gap_list in gaps.items():
            if gap_list:
                avg_gaps[bonus] = sum(gap_list) / len(gap_list)
            else:
                avg_gaps[bonus] = float('inf')

        # Find current gaps
        current_gaps = {}
        for bonus in self.bonus_types:
            # Find last occurrence
            for i in range(len(rounds) - 1, -1, -1):
                if rounds[i].get('segment') == bonus:
                    current_gaps[bonus] = len(rounds) - 1 - i
                    break
            else:
                current_gaps[bonus] = len(rounds)

        # Calculate probability based on gap
        predictions = {}
        for bonus in self.bonus_types:
            if avg_gaps[bonus] == float('inf'):
                predictions[bonus] = 0.25  # Equal probability
            else:
                # Higher probability if current gap > average gap
                ratio = current_gaps[bonus] / avg_gaps[bonus]
                predictions[bonus] = min(ratio, 1.0)

        # Normalize
        total = sum(predictions.values())
        if total > 0:
            predictions = {k: v / total for k, v in predictions.items()}

        return predictions