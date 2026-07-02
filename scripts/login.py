"""扫码登录刷新平台 Cookie：python scripts/login.py xiaohongshu

打开真实 Chrome 到平台登录页，人工扫码登录后按回车，保存 storage_state 到
cookies/<platform>_uploader/account.json（不入 Git，L1-S2）。
"""

import argparse
import asyncio

from src.publishing.browser import cookie_path, real_chrome_context

LOGIN_URLS = {
    "xiaohongshu": "https://creator.xiaohongshu.com/login",
    "douyin": "https://creator.douyin.com/",
    "bilibili": "https://member.bilibili.com/platform/home",
    "shipinhao": "https://channels.weixin.qq.com/platform",
    "gongzhonghao": "https://mp.weixin.qq.com/",
}


async def login(platform: str) -> None:
    async with real_chrome_context() as context:
        page = await context.new_page()
        await page.goto(LOGIN_URLS[platform])
        input(f"请在浏览器中完成 {platform} 扫码登录，完成后按回车保存 Cookie...")
        path = cookie_path(platform)
        path.parent.mkdir(parents=True, exist_ok=True)
        await context.storage_state(path=str(path))
        print(f"已保存登录态到 {path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="扫码登录刷新平台 Cookie")
    parser.add_argument("platform", choices=sorted(LOGIN_URLS))
    args = parser.parse_args()
    asyncio.run(login(args.platform))


if __name__ == "__main__":
    main()
