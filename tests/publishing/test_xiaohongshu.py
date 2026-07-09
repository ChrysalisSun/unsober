from datetime import datetime

from src.common.models import ContentItem, ContentType, Platform, ReviewStatus
from src.publishing.throttle import PublishThrottle
from src.publishing.xiaohongshu import XiaohongshuImagePublisher


def _content(review_status: ReviewStatus, asset_paths: list[str]) -> ContentItem:
    return ContentItem(
        id="c1",
        title="标题",
        body="正文",
        content_type=ContentType.IMAGE_TEXT,
        target_platforms=[Platform.XIAOHONGSHU],
        asset_paths=asset_paths,
        review_status=review_status,
        created_at=datetime(2026, 7, 2),
    )


def _publisher() -> XiaohongshuImagePublisher:
    return XiaohongshuImagePublisher(
        throttle=PublishThrottle(min_interval_seconds=0, max_jitter_seconds=0)
    )


async def test_refuses_unreviewed_content() -> None:
    result = await _publisher().publish(_content(ReviewStatus.PENDING, ["a.png"]))
    assert not result.success
    assert result.error is not None and "L1-P4" in result.error


async def test_requires_assets() -> None:
    result = await _publisher().publish(_content(ReviewStatus.APPROVED, []))
    assert not result.success
    assert result.error is not None and "图片" in result.error
