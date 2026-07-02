"""SQLAlchemy ORM 模型：内容表与发布任务表。"""

from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from src.common.models import ContentType, Platform, PublishStatus, ReviewStatus


class Base(DeclarativeBase):
    pass


class ContentRecord(Base):
    __tablename__ = "contents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    title: Mapped[str] = mapped_column(String(255))
    body: Mapped[str] = mapped_column(Text)
    content_type: Mapped[ContentType] = mapped_column(String(32))
    target_platforms: Mapped[list[str]] = mapped_column(JSON)
    asset_paths: Mapped[list[str]] = mapped_column(JSON, default=list)
    tags: Mapped[list[str]] = mapped_column(JSON, default=list)
    review_status: Mapped[ReviewStatus] = mapped_column(String(16), default=ReviewStatus.PENDING)
    review_note: Mapped[str | None] = mapped_column(Text, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime)


class PublishTaskRecord(Base):
    __tablename__ = "publish_tasks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    content_id: Mapped[str] = mapped_column(ForeignKey("contents.id"))
    platform: Mapped[Platform] = mapped_column(String(32))
    status: Mapped[PublishStatus] = mapped_column(String(16), default=PublishStatus.QUEUED)
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime, default=None)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    max_retries: Mapped[int] = mapped_column(Integer, default=3)
    result_url: Mapped[str | None] = mapped_column(String(512), default=None)
    error: Mapped[str | None] = mapped_column(Text, default=None)
