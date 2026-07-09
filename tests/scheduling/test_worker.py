from datetime import datetime

from sqlalchemy.orm import Session

from src.common.interfaces import PublishResult
from src.common.models import (
    ContentItem,
    ContentType,
    Platform,
    PublishStatus,
    PublishTask,
    ReviewStatus,
)
from src.scheduling.worker import PublishWorker
from src.storage import repository


class FakePublisher:
    platform = Platform.XIAOHONGSHU

    def __init__(self, result: PublishResult):
        self.result = result

    async def publish(self, content: ContentItem) -> PublishResult:
        return self.result


def _seed(session: Session, max_retries: int = 3) -> None:
    repository.save_content(
        session,
        ContentItem(
            id="c1",
            title="标题",
            body="正文",
            content_type=ContentType.IMAGE_TEXT,
            target_platforms=[Platform.XIAOHONGSHU],
            review_status=ReviewStatus.APPROVED,
            created_at=datetime(2026, 7, 2),
        ),
    )
    repository.save_publish_task(
        session,
        PublishTask(
            id="t1", content_id="c1", platform=Platform.XIAOHONGSHU, max_retries=max_retries
        ),
    )
    session.flush()


def _task_status(session: Session, status: PublishStatus) -> list[PublishTask]:
    return repository.list_tasks_by_status(session, status)


async def test_success(session: Session) -> None:
    _seed(session)
    worker = PublishWorker({Platform.XIAOHONGSHU: FakePublisher(
        PublishResult(success=True, url="https://xhs/1"))})
    assert await worker.run_once(session) == 1
    done = _task_status(session, PublishStatus.SUCCEEDED)
    assert len(done) == 1 and done[0].result_url == "https://xhs/1"


async def test_failure_requeues_then_fails(session: Session) -> None:
    _seed(session, max_retries=2)
    worker = PublishWorker({Platform.XIAOHONGSHU: FakePublisher(
        PublishResult(success=False, error="boom"))})
    await worker.run_once(session)
    queued = _task_status(session, PublishStatus.QUEUED)
    assert len(queued) == 1 and queued[0].retry_count == 1
    await worker.run_once(session)
    failed = _task_status(session, PublishStatus.FAILED)
    assert len(failed) == 1 and failed[0].error == "boom"


async def test_manual_action_defers_task(session: Session) -> None:
    _seed(session)
    worker = PublishWorker({Platform.XIAOHONGSHU: FakePublisher(
        PublishResult(success=False, error="验证码", needs_manual_action=True))})
    assert await worker.run_once(session) == 1
    queued = _task_status(session, PublishStatus.QUEUED)
    assert len(queued) == 1
    assert queued[0].scheduled_at is not None
    assert queued[0].retry_count == 0
    assert await worker.run_once(session) == 0


async def test_missing_publisher_fails_task(session: Session) -> None:
    _seed(session)
    worker = PublishWorker({})
    await worker.run_once(session)
    failed = _task_status(session, PublishStatus.FAILED)
    assert len(failed) == 1 and failed[0].error is not None
