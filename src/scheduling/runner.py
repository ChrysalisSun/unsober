"""APScheduler 接入：周期性驱动 PublishWorker 消费发布队列。

启动：python -m src.scheduling.runner
"""

import asyncio
import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from src.common.models import Platform
from src.publishing.xiaohongshu import XiaohongshuImagePublisher
from src.scheduling.worker import PublishWorker
from src.storage.db import session_scope

logger = logging.getLogger(__name__)

POLL_INTERVAL_SECONDS = 60


def build_worker() -> PublishWorker:
    return PublishWorker(publishers={Platform.XIAOHONGSHU: XiaohongshuImagePublisher()})


async def tick(worker: PublishWorker) -> None:
    with session_scope() as session:
        processed = await worker.run_once(session)
    if processed:
        logger.info("本轮处理发布任务 %d 个", processed)


async def run_forever() -> None:
    worker = build_worker()
    scheduler = AsyncIOScheduler()
    scheduler.add_job(tick, "interval", seconds=POLL_INTERVAL_SECONDS, args=[worker])
    scheduler.start()
    logger.info("发布调度已启动，每 %d 秒轮询一次队列", POLL_INTERVAL_SECONDS)
    await asyncio.Event().wait()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run_forever())
