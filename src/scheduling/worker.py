"""发布队列 worker：消费 QUEUED 任务，调用发布层，失败重试最多 max_retries 次。"""

import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from src.common.interfaces import Publisher
from src.common.models import Platform, PublishStatus, PublishTask
from src.storage import repository

logger = logging.getLogger(__name__)

MANUAL_ACTION_BACKOFF = timedelta(minutes=30)


class PublishWorker:
    def __init__(self, publishers: dict[Platform, Publisher]):
        self.publishers = publishers

    def _due(self, task: PublishTask) -> bool:
        return task.scheduled_at is None or task.scheduled_at <= datetime.now(UTC).replace(
            tzinfo=None
        )

    async def run_once(self, session: Session) -> int:
        """处理一轮排队任务，返回处理数量。单任务失败不阻塞其他任务。"""
        processed = 0
        for task in repository.list_tasks_by_status(session, PublishStatus.QUEUED):
            if not self._due(task):
                continue
            await self._process(session, task)
            processed += 1
        return processed

    async def _process(self, session: Session, task: PublishTask) -> None:
        publisher = self.publishers.get(task.platform)
        if publisher is None:
            task.status = PublishStatus.FAILED
            task.error = f"平台 {task.platform.value} 无可用发布器"
            repository.update_publish_task(session, task)
            return
        content = repository.get_content(session, task.content_id)
        if content is None:
            task.status = PublishStatus.FAILED
            task.error = f"内容不存在：{task.content_id}"
            repository.update_publish_task(session, task)
            return
        task.status = PublishStatus.PUBLISHING
        repository.update_publish_task(session, task)
        try:
            result = await publisher.publish(content)
        except Exception as exc:
            logger.exception("发布任务异常：%s", task.id)
            self._handle_failure(session, task, str(exc))
            return
        if result.success:
            task.status = PublishStatus.SUCCEEDED
            task.result_url = result.url
            task.error = None
            repository.update_publish_task(session, task)
            logger.info("发布成功：%s -> %s", task.id, result.url)
        elif result.needs_manual_action:
            task.status = PublishStatus.QUEUED
            task.error = result.error
            task.scheduled_at = datetime.now(UTC).replace(tzinfo=None) + MANUAL_ACTION_BACKOFF
            repository.update_publish_task(session, task)
            logger.warning("任务需人工处理，延后重试：%s（%s）", task.id, result.error)
        else:
            self._handle_failure(session, task, result.error or "未知错误")

    def _handle_failure(self, session: Session, task: PublishTask, error: str) -> None:
        task.retry_count += 1
        task.error = error
        if task.retry_count >= task.max_retries:
            task.status = PublishStatus.FAILED
            logger.error("任务重试耗尽转 FAILED：%s（%s）", task.id, error)
        else:
            task.status = PublishStatus.QUEUED
            logger.warning(
                "任务失败进入重试（%d/%d）：%s", task.retry_count, task.max_retries, task.id
            )
        repository.update_publish_task(session, task)
