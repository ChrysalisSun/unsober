"""选题：按「人间不清醒」调性生成选题清单。"""

from src.production.llm import LLMClient

TOPIC_SYSTEM_PROMPT = (
    "你是内容号「人间不清醒」的选题策划。调性：生活感觉、清醒思考、情感共鸣。"
    "禁止违法违规、涉政涉黄涉暴选题。每行输出一个选题标题，不加序号和其他说明。"
)


async def generate_topics(client: LLMClient, direction: str, count: int = 5) -> list[str]:
    user = f"围绕方向「{direction}」生成 {count} 个选题标题。"
    text = await client.complete(TOPIC_SYSTEM_PROMPT, user)
    return [line.strip() for line in text.splitlines() if line.strip()][:count]
