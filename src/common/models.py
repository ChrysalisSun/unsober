"""层间共享数据模型：各层通过这些 schema 通信，不跨层直接调用。"""

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field


class Platform(StrEnum):
    XIAOHONGSHU = "xiaohongshu"
    DOUYIN = "douyin"
    BILIBILI = "bilibili"
    SHIPINHAO = "shipinhao"
    GONGZHONGHAO = "gongzhonghao"


class ContentType(StrEnum):
    IMAGE_TEXT = "image_text"
    VIDEO = "video"


class ReviewStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class PublishStatus(StrEnum):
    QUEUED = "queued"
    PUBLISHING = "publishing"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class ContentItem(BaseModel):
    """一条待发布内容（生产层产出，经审核层流转到发布层）。"""

    id: str
    title: str
    body: str
    content_type: ContentType
    target_platforms: list[Platform]
    asset_paths: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    review_status: ReviewStatus = ReviewStatus.PENDING
    created_at: datetime


class PublishTask(BaseModel):
    """单平台发布任务（调度层排队，发布层执行）。"""

    id: str
    content_id: str
    platform: Platform
    status: PublishStatus = PublishStatus.QUEUED
    scheduled_at: datetime | None = None
    retry_count: int = 0
    max_retries: int = 3
    result_url: str | None = None
    error: str | None = None
