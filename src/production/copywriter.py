"""文案生成：按目标平台风格生成正文，产出内容进入人工审核队列（L1-P4）。"""

import uuid
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from src.common.models import ContentItem, ContentType, Platform
from src.production.llm import LLMClient
from src.storage import repository

AI_GENERATED_TAG = "AI生成"

PLATFORM_STYLES: dict[Platform, str] = {
    Platform.XIAOHONGSHU: "小红书笔记风格：重情绪与话题标签，口语化，分段短句，带 emoji",
    Platform.DOUYIN: "抖音口播脚本风格：前 3 秒必须有钩子，节奏快，口语化",
    Platform.BILIBILI: "B站视频文案风格：有梗、真诚，适合中长视频开场与推进",
    Platform.SHIPINHAO: "视频号风格：短标题，情感共鸣，适合中年向分享",
    Platform.GONGZHONGHAO: "公众号文章风格：结构完整，标题克制，可深度展开",
}

COPY_SYSTEM_PROMPT = (
    "你是内容号「人间不清醒」的文案作者。调性：生活感觉、清醒思考、情感共鸣。"
    "禁止生成违法违规内容；引用他人观点须标注来源；不得编造数据。"
)


async def generate_copy(client: LLMClient, topic: str, platform: Platform) -> str:
    user = f"选题：「{topic}」\n平台要求：{PLATFORM_STYLES[platform]}\n请直接输出正文文案。"
    return await client.complete(COPY_SYSTEM_PROMPT, user)


async def produce_content(
    session: Session,
    client: LLMClient,
    topic: str,
    target_platforms: list[Platform],
    content_type: ContentType = ContentType.IMAGE_TEXT,
) -> ContentItem:
    """生成一条内容并存入审核队列（review_status=PENDING，带 AI 生成标注）。"""
    body = await generate_copy(client, topic, target_platforms[0])
    item = ContentItem(
        id=str(uuid.uuid4()),
        title=topic,
        body=body,
        content_type=content_type,
        target_platforms=target_platforms,
        tags=[AI_GENERATED_TAG],
        created_at=datetime.now(UTC),
    )
    repository.save_content(session, item)
    return item
