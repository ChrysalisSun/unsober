from datetime import datetime

from sqlalchemy.orm import Session

from src.common.models import (
    ContentItem,
    ContentType,
    Platform,
    PublishStatus,
    ReviewStatus,
)
from src.storage import repository


def _make_content(content_id: str = "c1") -> ContentItem:
    return ContentItem(
        id=content_id,
        title="标题",
        body="正文",
        content_type=ContentType.IMAGE_TEXT,
        target_platforms=[Platform.XIAOHONGSHU, Platform.DOUYIN],
        created_at=datetime(2026, 7, 2),
    )


def test_save_and_get_content(session: Session) -> None:
    repository.save_content(session, _make_content())
    item = repository.get_content(session, "c1")
    assert item is not None
    assert item.title == "标题"
    assert item.target_platforms == [Platform.XIAOHONGSHU, Platform.DOUYIN]
    assert item.review_status is ReviewStatus.PENDING


def test_list_and_set_review_status(session: Session) -> None:
    repository.save_content(session, _make_content())
    assert len(repository.list_contents_by_status(session, ReviewStatus.PENDING)) == 1
    assert repository.set_review_status(session, "c1", ReviewStatus.APPROVED, "ok")
    assert repository.list_contents_by_status(session, ReviewStatus.PENDING) == []
    assert len(repository.list_contents_by_status(session, ReviewStatus.APPROVED)) == 1
    assert not repository.set_review_status(session, "missing", ReviewStatus.APPROVED)


def test_list_tasks_by_status_empty(session: Session) -> None:
    assert repository.list_tasks_by_status(session, PublishStatus.QUEUED) == []
