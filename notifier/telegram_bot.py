"""
Telegram Bot for Notifications
"""

import asyncio
import logging
from typing import Optional
from telegram import Bot
from telegram.error import TelegramError
import os

logger = logging.getLogger(__name__)


class TelegramNotifier:
    def __init__(self, token: str = None, chat_id: str = None):
        self.token = token or os.getenv('TELEGRAM_BOT_TOKEN')
        self.chat_id = chat_id or os.getenv('TELEGRAM_CHAT_ID')

        if not self.token or not self.chat_id:
            raise ValueError("Telegram credentials not configured")

        self.bot = Bot(token=self.token)
        self.enabled = True

        logger.info("Telegram notifier initialized")

    async def send_message(self, text: str, parse_mode: str = 'HTML') -> bool:
        """Send text message"""
        if not self.enabled:
            return False

        try:
            await self.bot.send_message(
                chat_id=self.chat_id,
                text=text,
                parse_mode=parse_mode
            )
            return True
        except TelegramError as e:
            logger.error(f"Telegram send error: {e}")
            return False

    async def notify_spin_result(self, segment: str, multiplier: int = 1):
        """Notify about spin result"""
        emoji_map = {
            '1': '1️⃣', '2': '2️⃣', '5': '5️⃣', '10': '🔟',
            'COIN': '🪙', 'PACHINKO': '🎰',
            'CASH_HUNT': '💰', 'CRAZY_TIME': '🎪'
        }

        emoji = emoji_map.get(segment, '🎲')
        message = f"{emoji} <b>Result:</b> {segment}"

        if multiplier > 1:
            message += f" x{multiplier} 🔥"

        await self.send_message(message)

    async def notify_bonus_trigger(self, bonus_type: str):
        """Notify about bonus trigger"""
        message = f"🎉 <b>BONUS TRIGGERED!</b>\n\n🎰 {bonus_type}"
        await self.send_message(message)

    async def notify_prediction(self, predicted: str, confidence: float):
        """Notify about high-confidence prediction"""
        if confidence > 0.30:  # Only notify for high confidence
            message = (
                f"🤖 <b>ML Prediction</b>\n\n"
                f"Segment: <b>{predicted}</b>\n"
                f"Confidence: {confidence * 100:.1f}%"
            )
            await self.send_message(message)

    async def notify_pattern_detected(self, pattern: str, details: str):
        """Notify about detected pattern"""
        message = (
            f"📊 <b>Pattern Detected!</b>\n\n"
            f"Pattern: {pattern}\n"
            f"Details: {details}"
        )
        await self.send_message(message)

    async def notify_long_bonus_gap(self, rounds: int):
        """Notify about long gap since last bonus"""
        if rounds > 50:
            message = (
                f"⚠️ <b>Long Bonus Gap</b>\n\n"
                f"Rounds since last bonus: {rounds}\n"
                f"Bonus expected soon!"
            )
            await self.send_message(message)

    async def send_daily_summary(self, stats: dict):
        """Send daily statistics summary"""
        message = (
            f"📈 <b>Daily Summary</b>\n\n"
            f"Total Rounds: {stats.get('total_rounds', 0)}\n"
            f"Bonuses Hit: {stats.get('bonus_count', 0)}\n"
            f"Bonus Rate: {stats.get('bonus_percentage', 0):.1f}%\n"
            f"Prediction Accuracy: {stats.get('accuracy', 0):.1f}%"
        )
        await self.send_message(message)

    def disable(self):
        """Disable notifications"""
        self.enabled = False
        logger.info("Telegram notifications disabled")

    def enable(self):
        """Enable notifications"""
        self.enabled = True
        logger.info("Telegram notifications enabled")