"""发布限速：连续发布间隔 ≥ 最小间隔 + 随机抖动（L1-P1）。"""

import asyncio
import logging
import random
import time

from src.common.config import get_settings

logger = logging.getLogger(__name__)


class PublishThrottle:
    """跨平台共用的发布节流器。"""

    def __init__(self, min_interval_seconds: int | None = None, max_jitter_seconds: int = 30):
        settings = get_settings()
        self.min_interval = (
            min_interval_seconds
            if min_interval_seconds is not None
            else settings.publish_min_interval_seconds
        )
        self.max_jitter = max_jitter_seconds
        self._last_publish_at: float | None = None

    def next_delay(self) -> float:
        """计算距下次允许发布的等待秒数（含随机抖动）。"""
        jitter = random.uniform(0, self.max_jitter)
        if self._last_publish_at is None:
            return 0.0
        elapsed = time.monotonic() - self._last_publish_at
        return max(0.0, self.min_interval - elapsed) + jitter

    async def wait(self) -> None:
        delay = self.next_delay()
        if delay > 0:
            logger.info("发布限速：等待 %.1f 秒", delay)
            await asyncio.sleep(delay)
        self._last_publish_at = time.monotonic()
