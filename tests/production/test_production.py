from sqlalchemy.orm import Session

from src.common.models import Platform, ReviewStatus
from src.production.copywriter import AI_GENERATED_TAG, produce_content
from src.production.topics import generate_topics
from src.storage import repository


class FakeLLM:
    def __init__(self, reply: str):
        self.reply = reply
        self.calls: list[tuple[str, str]] = []

    async def complete(self, system: str, user: str) -> str:
        self.calls.append((system, user))
        return self.reply


async def test_generate_topics_parses_lines() -> None:
    client = FakeLLM("选题一\n\n选题二\n选题三\n选题四\n选题五\n选题六")
    topics = await generate_topics(client, "成年人崩溃瞬间", count=5)
    assert topics == ["选题一", "选题二", "选题三", "选题四", "选题五"]


async def test_produce_content_enters_review_queue(session: Session) -> None:
    client = FakeLLM("生成的正文")
    item = await produce_content(session, client, "深夜加班的清醒", [Platform.XIAOHONGSHU])
    assert item.review_status is ReviewStatus.PENDING
    assert AI_GENERATED_TAG in item.tags
    saved = repository.get_content(session, item.id)
    assert saved is not None and saved.body == "生成的正文"
    assert "小红书" in client.calls[0][1]
