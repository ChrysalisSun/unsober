"""浏览器与 Cookie 管理：发布须使用本机真实 Chrome（L1-P5），Cookie 登录态不入库（L1-S2）。"""

import json
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from playwright.async_api import BrowserContext, async_playwright

from src.common.config import get_settings

logger = logging.getLogger(__name__)

COOKIES_DIR = Path("cookies")


def cookie_path(platform: str) -> Path:
    return COOKIES_DIR / f"{platform}_uploader" / "account.json"


def has_cookie(platform: str) -> bool:
    """检查平台 Cookie 文件是否存在且为合法 storage_state。"""
    path = cookie_path(platform)
    if not path.is_file():
        return False
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return False
    return bool(state.get("cookies"))


@asynccontextmanager
async def real_chrome_context(platform: str | None = None) -> AsyncIterator[BrowserContext]:
    """启动本机真实 Chrome（非 bundled Chromium），可选加载平台 Cookie 登录态。"""
    settings = get_settings()
    if not settings.chrome_executable_path:
        raise RuntimeError("CHROME_EXECUTABLE_PATH 未配置：发布必须使用本机真实 Chrome（L1-P5）")
    storage_state = None
    if platform is not None:
        if not has_cookie(platform):
            raise RuntimeError(
                f"平台 {platform} Cookie 缺失或无效，请先运行 scripts/login.py 扫码登录"
            )
        storage_state = str(cookie_path(platform))
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=settings.chrome_executable_path, headless=False
        )
        context = await browser.new_context(storage_state=storage_state)
        try:
            yield context
        finally:
            await context.close()
            await browser.close()
