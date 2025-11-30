"""
Streak Detection and Pattern Analysis
"""

import logging
from typing import List, Dict, Tuple
from collections import Counter

logger = logging.getLogger(__name__)


class StreakDetector:
    def __init__(self):
        self.segments = ['1', '2', '5', '10', 'COIN', 'PACHINKO', 'CASH_HUNT', 'CRAZY_TIME']
        self.number_segments = ['1', '2', '5', '10']
        self.bonus_segments = ['COIN', 'PACHINKO', 'CASH_HUNT', 'CRAZY_TIME']

    def detect_streaks(self, rounds: List[Dict]) -> Dict:
        """Detect all types of streaks"""
        if not rounds:
            return {}

        results = {}

        # Current streaks
        results['current_streaks'] = self.get_current_streaks(rounds)

        # Longest streaks in history
        results['longest_streaks'] = self.get_longest_streaks(rounds)

        # Bonus drought
        results['bonus_drought'] = self.get_bonus_drought(rounds)

        # Hot/cold analysis
        results['hot_cold'] = self.analyze_hot_cold(rounds)

        # Recent patterns
        results['patterns'] = self.detect_patterns(rounds)

        return results

    def get_current_streaks(self, rounds: List[Dict]) -> Dict[str, int]:
        """Get current streak for each segment"""
        streaks = {seg: 0 for seg in self.segments}

        for seg in self.segments:
            for round_data in reversed(rounds):
                if round_data['segment'] == seg:
                    streaks[seg] += 1
                else:
                    break

        return streaks

    def get_longest_streaks(self, rounds: List[Dict]) -> Dict[str, int]:
        """Find longest streak for each segment"""
        longest = {seg: 0 for seg in self.segments}
        current = {seg: 0 for seg in self.segments}

        for round_data in rounds:
            seg = round_data['segment']

            # Increment current streak
            current[seg] += 1

            # Reset other streaks
            for other_seg in self.segments:
                if other_seg != seg:
                    longest[other_seg] = max(longest[other_seg], current[other_seg])
                    current[other_seg] = 0

        # Final update
        for seg in self.segments:
            longest[seg] = max(longest[seg], current[seg])

        return longest

    def get_bonus_drought(self, rounds: List[Dict]) -> Dict:
        """Analyze bonus drought (rounds since last bonus)"""
        rounds_since_bonus = 0
        last_bonus_type = None
        longest_drought = 0
        current_drought = 0

        for round_data in reversed(rounds):
            seg = round_data['segment']

            if seg in self.bonus_segments:
                if rounds_since_bonus == 0:
                    last_bonus_type = seg

                longest_drought = max(longest_drought, current_drought)
                current_drought = 0
            else:
                rounds_since_bonus += 1 if last_bonus_type is None else 0
                current_drought += 1

        # Calculate average gap
        bonus_positions = []
        for i, round_data in enumerate(rounds):
            if round_data['segment'] in self.bonus_segments:
                bonus_positions.append(i)

        gaps = []
        for i in range(1, len(bonus_positions)):
            gap = bonus_positions[i] - bonus_positions[i - 1] - 1
            gaps.append(gap)

        average_gap = sum(gaps) / len(gaps) if gaps else 0

        return {
            'rounds_since_last_bonus': rounds_since_bonus,
            'last_bonus_type': last_bonus_type,
            'longest_drought': longest_drought,
            'average_gap': average_gap,
            'current_drought': current_drought
        }

    def analyze_hot_cold(self, rounds: List[Dict], window: int = 50) -> Dict:
        """Analyze hot and cold segments in recent window"""
        if len(rounds) < window:
            window = len(rounds)

        recent_rounds = rounds[-window:]

        # Count occurrences
        counts = Counter(r['segment'] for r in recent_rounds)

        # Calculate expected frequency
        expected = {
            '1': 21 / 54, '2': 13 / 54, '5': 7 / 54, '10': 4 / 54,
            'COIN': 4 / 54, 'PACHINKO': 2 / 54,
            'CASH_HUNT': 2 / 54, 'CRAZY_TIME': 1 / 54
        }

        hot_cold = {}
        for seg in self.segments:
            actual_count = counts.get(seg, 0)
            expected_count = expected[seg] * window

            deviation = ((actual_count - expected_count) / expected_count * 100) if expected_count > 0 else 0

            if deviation > 30:
                status = 'HOT'
            elif deviation < -30:
                status = 'COLD'
            else:
                status = 'NORMAL'

            hot_cold[seg] = {
                'status': status,
                'actual': actual_count,
                'expected': expected_count,
                'deviation_pct': deviation
            }

        return hot_cold

    def detect_patterns(self, rounds: List[Dict], min_length: int = 3) -> List[Dict]:
        """Detect repeating patterns"""
        if len(rounds) < min_length * 2:
            return []

        patterns_found = []
        segments_only = [r['segment'] for r in rounds]

        # Check for repeating sequences
        for length in range(min_length, min(10, len(segments_only) // 2)):
            for i in range(len(segments_only) - length * 2 + 1):
                pattern = segments_only[i:i + length]

                # Check if pattern repeats immediately after
                next_sequence = segments_only[i + length:i + length * 2]

                if pattern == next_sequence:
                    patterns_found.append({
                        'pattern': pattern,
                        'length': length,
                        'position': i,
                        'type': 'immediate_repeat'
                    })

        # Check for alternating patterns
        alternating = self.find_alternating_patterns(segments_only)
        patterns_found.extend(alternating)

        return patterns_found

    def find_alternating_patterns(self, segments: List[str]) -> List[Dict]:
        """Find alternating patterns (A-B-A-B or similar)"""
        patterns = []

        for i in range(len(segments) - 4):
            # Check for 2-element alternation
            if (segments[i] == segments[i + 2] == segments[i + 4] and
                    segments[i + 1] == segments[i + 3] and
                    segments[i] != segments[i + 1]):
                patterns.append({
                    'pattern': [segments[i], segments[i + 1]],
                    'length': 5,
                    'position': i,
                    'type': 'alternating'
                })

        return patterns

    def get_segment_gaps(self, rounds: List[Dict], segment: str) -> List[int]:
        """Calculate gaps between specific segment occurrences"""
        positions = [i for i, r in enumerate(rounds) if r['segment'] == segment]

        gaps = []
        for i in range(1, len(positions)):
            gap = positions[i] - positions[i - 1] - 1
            gaps.append(gap)

        return gaps

    def predict_next_bonus(self, rounds: List[Dict]) -> Dict:
        """Predict when next bonus might occur"""
        drought_info = self.get_bonus_drought(rounds)

        current_drought = drought_info['current_drought']
        average_gap = drought_info['average_gap']

        if average_gap == 0:
            return {
                'prediction': 'insufficient_data',
                'confidence': 0
            }

        # Calculate probability based on gap
        if current_drought < average_gap * 0.5:
            probability = 'LOW'
            confidence = 0.3
        elif current_drought < average_gap:
            probability = 'MEDIUM'
            confidence = 0.5
        elif current_drought < average_gap * 1.5:
            probability = 'HIGH'
            confidence = 0.7
        else:
            probability = 'VERY_HIGH'
            confidence = 0.9

        return {
            'prediction': probability,
            'confidence': confidence,
            'current_drought': current_drought,
            'average_gap': average_gap,
            'expected_in': max(0, average_gap - current_drought)
        }