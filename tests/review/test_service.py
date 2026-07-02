from datetime import datetime

import pytest
from sqlalchemy.orm import Session

from src.common.models import (
    ContentItem,
    ContentType,
    Platform,
    PublishStatus,
    ReviewStatus,
)
from src.review import service
from src.storage import repository


def _save_content(session: Session, content_id: str = "c1") -> None:
    repository.save_content(
        session,
        ContentItem(
            id=content_id,
            title="标题",
            body="正文",
            content_type=ContentType.IMAGE_TEXT,
            target_platforms=[Platform.XIAOHONGSHU, Platform.DOUYIN],
            created_at=datetime(2026, 7, 2),
        ),
    )


def test_list_pending(session: Session) -> None:
    _save_content(session)
    assert [i.id for i in service.list_pending(session)] == ["c1"]


def test_approve_creates_publish_tasks(session: Session) -> None:
    _save_content(session)
    tasks = service.approve(session, "c1", note="ok")
    assert {t.platform for t in tasks} == {Platform.XIAOHONGSHU, Platform.DOUYIN}
    assert all(t.status is PublishStatus.QUEUED for t in tasks)
    session.flush()
    assert len(repository.list_tasks_by_status(session, PublishStatus.QUEUED)) == 2
    content = repository.get_content(session, "c1")
    assert content is not None and content.review_status is ReviewStatus.APPROVED


def test_reject(session: Session) -> None:
    _save_content(session)
    service.reject(session, "c1", note="调性不符")
    content = repository.get_content(session, "c1")
    assert content is not None and content.review_status is ReviewStatus.REJECTED


def test_approve_missing_raises(session: Session) -> None:
    with pytest.raises(KeyError):
        service.approve(session, "missing")
