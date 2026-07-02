"""FastAPI 入口：审核接口（人工审核卡点的 Web 形态）。

启动：uvicorn src.api.app:app --reload
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from src.common.models import ContentItem, PublishTask
from src.review import service
from src.storage.db import session_scope

app = FastAPI(title="unsober", description="人间不清醒 — 审核与调度 API")


class ReviewRequest(BaseModel):
    note: str | None = None


@app.get("/review/pending")
def list_pending() -> list[ContentItem]:
    with session_scope() as session:
        return service.list_pending(session)


@app.post("/review/{content_id}/approve")
def approve(content_id: str, request: ReviewRequest) -> list[PublishTask]:
    with session_scope() as session:
        try:
            return service.approve(session, content_id, request.note)
        except KeyError:
            raise HTTPException(status_code=404, detail="内容不存在") from None


@app.post("/review/{content_id}/reject")
def reject(content_id: str, request: ReviewRequest) -> dict[str, str]:
    with session_scope() as session:
        try:
            service.reject(session, content_id, request.note)
        except KeyError:
            raise HTTPException(status_code=404, detail="内容不存在") from None
    return {"status": "rejected"}
