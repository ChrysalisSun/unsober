"""审核层服务：人工审核卡点。通过审核后自动为目标平台生成发布任务。

AI 不得跳过本层直接发布（L1-P4）。
"""

import uuid

from sqlalchemy.orm import Session

from src.common.models import ContentItem, PublishTask, ReviewStatus
from src.storage import repository


def list_pending(session: Session) -> list[ContentItem]:
    return repository.list_contents_by_status(session, ReviewStatus.PENDING)


def approve(session: Session, content_id: str, note: str | None = None) -> list[PublishTask]:
    """通过审核，并为每个目标平台创建排队中的发布任务。"""
    if not repository.set_review_status(session, content_id, ReviewStatus.APPROVED, note):
        raise KeyError(f"content not found: {content_id}")
    content = repository.get_content(session, content_id)
    assert content is not None
    tasks = [
        PublishTask(id=str(uuid.uuid4()), content_id=content_id, platform=platform)
        for platform in content.target_platforms
    ]
    for task in tasks:
        repository.save_publish_task(session, task)
    return tasks


def reject(session: Session, content_id: str, note: str | None = None) -> None:
    if not repository.set_review_status(session, content_id, ReviewStatus.REJECTED, note):
        raise KeyError(f"content not found: {content_id}")
