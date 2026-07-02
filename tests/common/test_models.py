from datetime import datetime

from src.common.models import (
    ContentItem,
    ContentType,
    Platform,
    PublishStatus,
    PublishTask,
    ReviewStatus,
)


def test_content_item_defaults() -> None:
    item = ContentItem(
        id="c1",
        title="标题",
        body="正文",
        content_type=ContentType.IMAGE_TEXT,
        target_platforms=[Platform.XIAOHONGSHU],
        created_at=datetime(2026, 7, 2),
    )
    assert item.review_status is ReviewStatus.PENDING
    assert item.asset_paths == []


def test_publish_task_defaults() -> None:
    task = PublishTask(id="t1", content_id="c1", platform=Platform.DOUYIN)
    assert task.status is PublishStatus.QUEUED
    assert task.retry_count == 0
    assert task.max_retries == 3
