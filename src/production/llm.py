"""LLM 客户端：OpenAI 兼容 Chat Completions 接口（OpenAI / DeepSeek 通用）。"""

from typing import Protocol

import httpx

from src.common.config import get_settings


class LLMClient(Protocol):
    """层内 LLM 调用协议，便于测试替换。"""

    async def complete(self, system: str, user: str) -> str: ...


class OpenAICompatibleClient:
    def __init__(self, base_url: str, api_key: str, model: str, timeout: float = 60.0):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    @classmethod
    def from_settings(cls) -> "OpenAICompatibleClient":
        settings = get_settings()
        if settings.deepseek_api_key:
            return cls("https://api.deepseek.com/v1", settings.deepseek_api_key, "deepseek-chat")
        if settings.openai_api_key:
            return cls("https://api.openai.com/v1", settings.openai_api_key, "gpt-4o-mini")
        raise RuntimeError("未配置任何 LLM API Key（DEEPSEEK_API_KEY / OPENAI_API_KEY）")

    async def complete(self, system: str, user: str) -> str:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                },
            )
            response.raise_for_status()
            content: str = response.json()["choices"][0]["message"]["content"]
            return content
