"""
Machine Learning Probability Model for Crazy Time Prediction
"""

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
import logging
from typing import List, Dict, Tuple
import joblib
from pathlib import Path

logger = logging.getLogger(__name__)


class CrazyTimeProbabilityModel:
    def __init__(self):
        self.model = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            random_state=42
        )
        self.label_encoder = LabelEncoder()
        self.segments = ['1', '2', '5', '10', 'COIN', 'PACHINKO', 'CASH_HUNT', 'CRAZY_TIME']
        self.is_trained = False
        self.sequence_length = 10

        # Theoretical probabilities (based on wheel segments)
        self.theoretical_probs = {
            '1': 21 / 54,  # 21 segments
            '2': 13 / 54,  # 13 segments
            '5': 7 / 54,  # 7 segments
            '10': 4 / 54,  # 4 segments
            'COIN': 4 / 54,  # 4 segments
            'PACHINKO': 2 / 54,  # 2 segments
            'CASH_HUNT': 2 / 54,  # 2 segments
            'CRAZY_TIME': 1 / 54  # 1 segment
        }

    def prepare_features(self, sequence: List[str]) -> np.ndarray:
        """Convert sequence to feature vector"""
        features = []

        # Last N segments (one-hot encoded)
        for seg in sequence[-self.sequence_length:]:
            one_hot = [1 if seg == s else 0 for s in self.segments]
            features.extend(one_hot)

        # Pad if sequence is shorter
        while len(features) < self.sequence_length * len(self.segments):
            features.extend([0] * len(self.segments))

        # Segment frequency in sequence
        for seg in self.segments:
            count = sequence.count(seg)
            features.append(count / len(sequence) if sequence else 0)

        # Gaps since last bonus
        bonus_segments = ['COIN', 'PACHINKO', 'CASH_HUNT', 'CRAZY_TIME']
        gap = 0
        for seg in reversed(sequence):
            if seg in bonus_segments:
                break
            gap += 1
        features.append(gap)

        # Number segments ratio
        number_segments = ['1', '2', '5', '10']
        num_count = sum(1 for s in sequence if s in number_segments)
        features.append(num_count / len(sequence) if sequence else 0)

        return np.array(features).reshape(1, -1)

    def train(self, rounds: List[Dict]):
        """Train model on historical data"""
        if len(rounds) < 50:
            logger.warning("Insufficient data for training")
            return False

        try:
            X = []
            y = []

            # Create training samples
            for i in range(self.sequence_length, len(rounds)):
                # Get sequence
                sequence = [r['segment'] for r in rounds[i - self.sequence_length:i]]

                # Get next segment (target)
                target = rounds[i]['segment']

                # Prepare features
                features = self.prepare_features(sequence)
                X.append(features[0])
                y.append(target)

            X = np.array(X)
            y = np.array(y)

            # Train model
            self.model.fit(X, y)
            self.is_trained = True

            # Calculate accuracy
            score = self.model.score(X, y)
            logger.info(f"Model trained with accuracy: {score:.2%}")

            return True

        except Exception as e:
            logger.error(f"Training error: {e}")
            return False

    def predict_probabilities(self, recent_sequence: List[str]) -> Dict[str, float]:
        """Predict probabilities for next segment"""

        if not self.is_trained:
            # Return theoretical probabilities if not trained
            return self.theoretical_probs.copy()

        try:
            # Prepare features
            X = self.prepare_features(recent_sequence)

            # Get predictions
            proba = self.model.predict_proba(X)[0]
            classes = self.model.classes_

            # Create probability dictionary
            pred_probs = {cls: prob for cls, prob in zip(classes, proba)}

            # Fill missing segments with theoretical probability
            for seg in self.segments:
                if seg not in pred_probs:
                    pred_probs[seg] = self.theoretical_probs[seg]

            # Blend with theoretical (70% ML, 30% theoretical)
            blended_probs = {}
            for seg in self.segments:
                ml_prob = pred_probs.get(seg, self.theoretical_probs[seg])
                theo_prob = self.theoretical_probs[seg]
                blended_probs[seg] = 0.7 * ml_prob + 0.3 * theo_prob

            # Normalize
            total = sum(blended_probs.values())
            blended_probs = {k: v / total for k, v in blended_probs.items()}

            return blended_probs

        except Exception as e:
            logger.error(f"Prediction error: {e}")
            return self.theoretical_probs.copy()

    def get_hot_cold_analysis(self, rounds: List[Dict]) -> Dict:
        """Analyze hot and cold segments"""
        if not rounds:
            return {}

        expected_freq = {}
        actual_freq = {}

        total = len(rounds)

        for seg in self.segments:
            # Expected frequency
            expected_freq[seg] = self.theoretical_probs[seg] * total

            # Actual frequency
            actual_freq[seg] = sum(1 for r in rounds if r['segment'] == seg)

        # Calculate hot/cold status
        hot_cold = {}
        for seg in self.segments:
            diff = actual_freq[seg] - expected_freq[seg]
            percentage_diff = (diff / expected_freq[seg] * 100) if expected_freq[seg] > 0 else 0

            if percentage_diff > 20:
                status = 'HOT'
            elif percentage_diff < -20:
                status = 'COLD'
            else:
                status = 'NORMAL'

            hot_cold[seg] = {
                'status': status,
                'actual': actual_freq[seg],
                'expected': expected_freq[seg],
                'diff_percentage': percentage_diff
            }

        return hot_cold

    def save_model(self, filepath: str = 'models/crazytime_model.pkl'):
        """Save trained model"""
        try:
            Path(filepath).parent.mkdir(parents=True, exist_ok=True)
            joblib.dump({
                'model': self.model,
                'is_trained': self.is_trained
            }, filepath)
            logger.info(f"Model saved to {filepath}")
        except Exception as e:
            logger.error(f"Failed to save model: {e}")

    def load_model(self, filepath: str = 'models/crazytime_model.pkl'):
        """Load trained model"""
        try:
            if Path(filepath).exists():
                data = joblib.load(filepath)
                self.model = data['model']
                self.is_trained = data['is_trained']
                logger.info(f"Model loaded from {filepath}")
                return True
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
        return False