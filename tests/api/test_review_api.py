from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.api.app import app
from src.common.models import ContentItem, ContentType, Platform
from src.storage import db, repository
from src.storage.orm import Base


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    monkeypatch.setattr(db, "_engine", engine)
    monkeypatch.setattr(db, "_session_factory", sessionmaker(bind=engine))
    with db.session_scope() as session:
        repository.save_content(
            session,
            ContentItem(
                id="c1",
                title="标题",
                body="正文",
                content_type=ContentType.IMAGE_TEXT,
                target_platforms=[Platform.XIAOHONGSHU],
                created_at=datetime(2026, 7, 2),
            ),
        )
    return TestClient(app)


def test_list_pending(client: TestClient) -> None:
    response = client.get("/review/pending")
    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == ["c1"]


def test_approve_creates_tasks(client: TestClient) -> None:
    response = client.post("/review/c1/approve", json={"note": "ok"})
    assert response.status_code == 200
    tasks = response.json()
    assert len(tasks) == 1 and tasks[0]["platform"] == "xiaohongshu"
    assert client.get("/review/pending").json() == []


def test_reject(client: TestClient) -> None:
    response = client.post("/review/c1/reject", json={})
    assert response.status_code == 200
    assert client.get("/review/pending").json() == []


def test_approve_missing_404(client: TestClient) -> None:
    assert client.post("/review/missing/approve", json={}).status_code == 404
