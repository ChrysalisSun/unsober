"""端到端流程演示（不触真实平台、不需 API Key）：

生成内容 → 审核队列 → 人工通过 → 调度 worker 用模拟发布器发布。
运行：python scripts/demo_pipeline.py
"""

import asyncio
import logging

from src.common.interfaces import PublishResult
from src.common.models import ContentItem, Platform, PublishStatus, ReviewStatus
from src.production.copywriter import produce_content
from src.review import service as review_service
from src.scheduling.worker import PublishWorker
from src.storage import repository
from src.storage.db import session_scope

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")


class FakeLLM:
    """无 API Key 时的模拟 LLM。"""

    async def complete(self, system: str, user: str) -> str:
        return (
            "凌晨一点的便利店，比朋友圈真实多了。\n\n"
            "买关东煮的上班族、补货的店员、算零钱的学生——\n"
            "每个人都在认真地过自己的日子。\n\n"
            "人间不清醒，但人间值得。"
        )


class DryRunPublisher:
    """模拟发布器：不打开浏览器，只打印将要发布的内容。"""

    platform = Platform.XIAOHONGSHU

    async def publish(self, content: ContentItem) -> PublishResult:
        print(f"    [模拟发布] 平台=小红书 标题=《{content.title}》 正文 {len(content.body)} 字")
        return PublishResult(success=True, url="https://xiaohongshu.example/mock/12345")


async def main() -> None:
    with session_scope() as session:
        print("== 1. 内容生产（FakeLLM 生成文案，入审核队列）")
        item = await produce_content(
            session, FakeLLM(), "凌晨一点的便利店", [Platform.XIAOHONGSHU]
        )
        print(f"    生成内容 id={item.id} 状态={item.review_status.value} 标签={item.tags}")

        print("== 2. 审核队列（待人工审核）")
        for pending in review_service.list_pending(session):
            print(f"    待审：《{pending.title}》")

        print("== 3. 人工审核通过 -> 自动生成发布任务")
        tasks = review_service.approve(session, item.id, note="演示通过")
        for task in tasks:
            print(f"    任务 id={task.id} 平台={task.platform.value} 状态={task.status.value}")

        print("== 4. 调度 worker 消费队列（模拟发布器）")
        worker = PublishWorker({Platform.XIAOHONGSHU: DryRunPublisher()})
        processed = await worker.run_once(session)
        session.flush()
        print(f"    本轮处理任务数：{processed}")

        print("== 5. 发布结果")
        for task in repository.list_tasks_by_status(session, PublishStatus.SUCCEEDED):
            print(f"    成功：{task.id} -> {task.result_url}")

        content = repository.get_content(session, item.id)
        assert content is not None and content.review_status is ReviewStatus.APPROVED
        print("== 流程闭环完成（真实发布只需换成 XiaohongshuImagePublisher + Cookie）")


if __name__ == "__main__":
    asyncio.run(main())
