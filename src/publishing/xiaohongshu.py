"""小红书图文发布器（参考 social-auto-upload 的 xhs uploader 流程）。

发布前置：内容已人工审核（L1-P4）；遇验证码/弹窗暂停并通知人工，不得绕过（L1-P3）。
"""

import logging

from playwright.async_api import Page

from src.common.interfaces import PublishResult
from src.common.models import ContentItem, Platform, ReviewStatus
from src.publishing.browser import real_chrome_context
from src.publishing.throttle import PublishThrottle

logger = logging.getLogger(__name__)

CREATOR_PUBLISH_URL = "https://creator.xiaohongshu.com/publish/publish?source=official"
CAPTCHA_SELECTORS = [".captcha", "#captcha", "text=安全验证"]


class XiaohongshuImagePublisher:
    """小红书图文（笔记）发布器。"""

    platform = Platform.XIAOHONGSHU

    def __init__(self, throttle: PublishThrottle | None = None):
        self.throttle = throttle or PublishThrottle()

    async def publish(self, content: ContentItem) -> PublishResult:
        if content.review_status is not ReviewStatus.APPROVED:
            return PublishResult(success=False, error="内容未通过人工审核，禁止发布（L1-P4）")
        if not content.asset_paths:
            return PublishResult(success=False, error="图文发布至少需要一张图片")
        await self.throttle.wait()
        try:
            async with real_chrome_context(self.platform.value) as context:
                page = await context.new_page()
                await page.goto(CREATOR_PUBLISH_URL)
                if await self._has_captcha(page):
                    logger.warning("检测到验证码/安全验证，暂停发布等待人工处理（L1-P3）")
                    return PublishResult(
                        success=False, error="遇到安全验证，需人工处理", needs_manual_action=True
                    )
                await self._fill_and_submit(page, content)
                return PublishResult(success=True, url=page.url)
        except Exception as exc:
            logger.exception("小红书发布失败：%s", content.id)
            return PublishResult(success=False, error=str(exc))

    async def _has_captcha(self, page: Page) -> bool:
        for selector in CAPTCHA_SELECTORS:
            if await page.locator(selector).count() > 0:
                return True
        return False

    async def _fill_and_submit(self, page: Page, content: ContentItem) -> None:
        await page.click("text=上传图文")
        async with page.expect_file_chooser() as chooser_info:
            await page.click(".upload-input, input[type=file]", force=True)
        chooser = await chooser_info.value
        await chooser.set_files(content.asset_paths)
        await page.fill("input[placeholder*='标题']", content.title[:20])
        await page.fill("div[contenteditable='true']", content.body)
        for tag in content.tags:
            await page.type("div[contenteditable='true']", f" #{tag}")
            await page.keyboard.press("Enter")
        await page.click("button:has-text('发布')")
        await page.wait_for_load_state("networkidle")
