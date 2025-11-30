"""
Rounds Buffer - Circular buffer for recent game rounds
Stores and manages Crazy Time round data
"""

from collections import deque
from datetime import datetime
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class RoundsBuffer:
    """Circular buffer for storing Crazy Time rounds"""

    def __init__(self, max_size: int = 1000):
        """
        Initialize rounds buffer

        Args:
            max_size: Maximum number of rounds to store
        """
        self.max_size = max_size
        self.rounds = deque(maxlen=max_size)

        # Segment types
        self.segments = ['1', '2', '5', '10', 'COIN', 'PACHINKO', 'CASH_HUNT', 'CRAZY_TIME']
        self.number_segments = ['1', '2', '5', '10']
        self.bonus_segments = ['COIN', 'PACHINKO', 'CASH_HUNT', 'CRAZY_TIME']

        # Statistics tracking
        self.segment_counts = {seg: 0 for seg in self.segments}
        self.total_rounds = 0

        logger.info(f"RoundsBuffer initialized with max_size={max_size}")

    def add_round(self, round_data: Dict) -> bool:
        """
        Add new round to buffer

        Args:
            round_data: Dictionary containing round information
                Required keys: 'segment'
                Optional keys: 'timestamp', 'multiplier', 'bonus_triggered', 'round_id'

        Returns:
            bool: True if added successfully
        """
        try:
            # Validate round data
            if 'segment' not in round_data:
                logger.warning("Round data missing 'segment' key")
                return False

            segment = round_data['segment']

            # Validate segment
            if segment not in self.segments:
                logger.warning(f"Invalid segment: {segment}")
                return False

            # Add timestamp if not present
            if 'timestamp' not in round_data:
                round_data['timestamp'] = datetime.now()

            # Add to buffer
            self.rounds.append(round_data)

            # Update counts
            self.segment_counts[segment] += 1
            self.total_rounds += 1

            logger.debug(f"Round added: {segment} (Total: {self.total_rounds})")

            return True

        except Exception as e:
            logger.error(f"Error adding round: {e}")
            return False

    def get_recent_rounds(self, count: int = 50) -> List[Dict]:
        """
        Get most recent N rounds

        Args:
            count: Number of recent rounds to return

        Returns:
            List of round dictionaries
        """
        if count > len(self.rounds):
            count = len(self.rounds)

        return list(self.rounds)[-count:]

    def get_all_rounds(self) -> List[Dict]:
        """Get all rounds in buffer"""
        return list(self.rounds)

    def get_segment_frequency(self) -> Dict[str, float]:
        """
        Calculate frequency percentage of each segment

        Returns:
            Dictionary mapping segment to frequency percentage
        """
        if self.total_rounds == 0:
            return {seg: 0.0 for seg in self.segments}

        return {
            seg: (self.segment_counts[seg] / self.total_rounds) * 100
            for seg in self.segments
        }

    def get_last_n_segments(self, n: int = 10) -> List[str]:
        """
        Get last N segments only (not full round data)

        Args:
            n: Number of segments to return

        Returns:
            List of segment names
        """
        recent = self.get_recent_rounds(n)
        return [r['segment'] for r in recent]

    def get_streak_info(self, segment: str) -> Dict:
        """
        Get streak information for a specific segment

        Args:
            segment: Segment name (e.g., '1', 'COIN')

        Returns:
            Dictionary with streak information:
                - rounds_since_last: Rounds since last occurrence
                - longest_streak: Longest consecutive streak
                - current_streak: Current consecutive streak
        """
        if segment not in self.segments:
            logger.warning(f"Invalid segment: {segment}")
            return {}

        rounds_since_last = 0
        longest_streak = 0
        current_streak = 0
        found = False

        for round_data in reversed(self.rounds):
            if round_data['segment'] == segment:
                if not found:
                    found = True
                    rounds_since_last = 0
                current_streak += 1
                longest_streak = max(longest_streak, current_streak)
            else:
                if not found:
                    rounds_since_last += 1
                current_streak = 0

        return {
            'rounds_since_last': rounds_since_last if found else -1,
            'longest_streak': longest_streak,
            'current_streak': current_streak
        }

    def get_bonus_gaps(self) -> List[int]:
        """
        Calculate gaps (number of rounds) between bonus occurrences

        Returns:
            List of gap sizes
        """
        gaps = []
        gap_count = 0

        for round_data in reversed(self.rounds):
            if round_data['segment'] in self.bonus_segments:
                if gap_count > 0:
                    gaps.append(gap_count)
                gap_count = 0
            else:
                gap_count += 1

        return gaps

    def get_average_bonus_gap(self) -> float:
        """
        Get average gap between bonus occurrences

        Returns:
            Average gap size (float)
        """
        gaps = self.get_bonus_gaps()
        return sum(gaps) / len(gaps) if gaps else 0.0

    def get_current_bonus_drought(self) -> int:
        """
        Get current drought (rounds since last bonus)

        Returns:
            Number of rounds since last bonus
        """
        drought = 0

        for round_data in reversed(self.rounds):
            if round_data['segment'] in self.bonus_segments:
                break
            drought += 1

        return drought

    def get_statistics(self) -> Dict:
        """
        Get comprehensive statistics

        Returns:
            Dictionary with various statistics
        """
        if self.total_rounds == 0:
            return {
                'total_rounds': 0,
                'segment_frequency': {},
                'average_bonus_gap': 0,
                'bonus_percentage': 0,
                'current_bonus_drought': 0
            }

        # Calculate bonus percentage
        bonus_count = sum(
            self.segment_counts[seg]
            for seg in self.bonus_segments
        )
        bonus_percentage = (bonus_count / self.total_rounds) * 100

        # Get timestamps
        oldest = self.rounds[0]['timestamp'] if self.rounds else None
        newest = self.rounds[-1]['timestamp'] if self.rounds else None

        return {
            'total_rounds': self.total_rounds,
            'segment_frequency': self.get_segment_frequency(),
            'segment_counts': self.segment_counts.copy(),
            'average_bonus_gap': self.get_average_bonus_gap(),
            'bonus_percentage': bonus_percentage,
            'current_bonus_drought': self.get_current_bonus_drought(),
            'oldest_round': oldest,
            'newest_round': newest,
            'buffer_size': len(self.rounds),
            'buffer_full': len(self.rounds) == self.max_size
        }

    def get_segment_by_index(self, index: int) -> Optional[Dict]:
        """
        Get round by index

        Args:
            index: Index (0 = oldest, -1 = newest)

        Returns:
            Round dictionary or None
        """
        try:
            return self.rounds[index]
        except IndexError:
            return None

    def clear(self):
        """Clear all rounds from buffer"""
        self.rounds.clear()
        self.segment_counts = {seg: 0 for seg in self.segments}
        self.total_rounds = 0
        logger.info("Rounds buffer cleared")

    def __len__(self) -> int:
        """Return number of rounds in buffer"""
        return len(self.rounds)

    def __str__(self) -> str:
        """String representation"""
        return f"RoundsBuffer(size={len(self.rounds)}/{self.max_size}, total={self.total_rounds})"

    def __repr__(self) -> str:
        """Detailed representation"""
        return self.__str__()