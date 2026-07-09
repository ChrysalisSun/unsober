"""层间接口协议：各层依赖协议而非具体实现。"""

from typing import Protocol

from pydantic import BaseModel

from src.common.models import ContentItem, Platform


class PublishResult(BaseModel):
    success: bool
    url: str | None = None
    error: str | None = None
    needs_manual_action: bool = False


class Publisher(Protocol):
    """发布器协议：发布层各平台 uploader 须实现。"""

    platform: Platform

    async def publish(self, content: ContentItem) -> PublishResult: ...
