"""仓储层：内容与发布任务的持久化操作，供审核/调度/发布各层调用。"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.common.models import (
    ContentItem,
    ContentType,
    Platform,
    PublishStatus,
    PublishTask,
    ReviewStatus,
)
from src.storage.orm import ContentRecord, PublishTaskRecord


def _to_content_item(record: ContentRecord) -> ContentItem:
    return ContentItem(
        id=record.id,
        title=record.title,
        body=record.body,
        content_type=ContentType(record.content_type),
        target_platforms=[Platform(p) for p in record.target_platforms],
        asset_paths=record.asset_paths,
        tags=record.tags,
        review_status=ReviewStatus(record.review_status),
        created_at=record.created_at,
    )


def _to_publish_task(record: PublishTaskRecord) -> PublishTask:
    return PublishTask(
        id=record.id,
        content_id=record.content_id,
        platform=Platform(record.platform),
        status=PublishStatus(record.status),
        scheduled_at=record.scheduled_at,
        retry_count=record.retry_count,
        max_retries=record.max_retries,
        result_url=record.result_url,
        error=record.error,
    )


def save_content(session: Session, item: ContentItem) -> None:
    session.add(
        ContentRecord(
            id=item.id,
            title=item.title,
            body=item.body,
            content_type=item.content_type,
            target_platforms=[p.value for p in item.target_platforms],
            asset_paths=item.asset_paths,
            tags=item.tags,
            review_status=item.review_status,
            created_at=item.created_at,
        )
    )


def get_content(session: Session, content_id: str) -> ContentItem | None:
    record = session.get(ContentRecord, content_id)
    return _to_content_item(record) if record else None


def list_contents_by_status(session: Session, status: ReviewStatus) -> list[ContentItem]:
    records = session.scalars(
        select(ContentRecord)
        .where(ContentRecord.review_status == status)
        .order_by(ContentRecord.created_at)
    ).all()
    return [_to_content_item(r) for r in records]


def set_review_status(
    session: Session, content_id: str, status: ReviewStatus, note: str | None = None
) -> bool:
    record = session.get(ContentRecord, content_id)
    if record is None:
        return False
    record.review_status = status
    record.review_note = note
    return True


def save_publish_task(session: Session, task: PublishTask) -> None:
    session.add(
        PublishTaskRecord(
            id=task.id,
            content_id=task.content_id,
            platform=task.platform,
            status=task.status,
            scheduled_at=task.scheduled_at,
            retry_count=task.retry_count,
            max_retries=task.max_retries,
            result_url=task.result_url,
            error=task.error,
        )
    )


def update_publish_task(session: Session, task: PublishTask) -> bool:
    record = session.get(PublishTaskRecord, task.id)
    if record is None:
        return False
    record.status = task.status
    record.scheduled_at = task.scheduled_at
    record.retry_count = task.retry_count
    record.result_url = task.result_url
    record.error = task.error
    return True


def list_tasks_by_status(session: Session, status: PublishStatus) -> list[PublishTask]:
    records = session.scalars(
        select(PublishTaskRecord).where(PublishTaskRecord.status == status)
    ).all()
    return [_to_publish_task(r) for r in records]
