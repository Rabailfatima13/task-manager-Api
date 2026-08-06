import asyncio
import json

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import crud
from app.database import Base
from app.schemas import TaskCreate, UserCreate
from week5_orchestration.mcp_server import server


@pytest.fixture
def test_db(tmp_path, monkeypatch):
    """Point the MCP server at an isolated, throwaway SQLite file so tests
    never touch the app's real tasks.db / test.db."""
    engine = create_engine(
        f"sqlite:///{tmp_path / 'mcp_test.db'}",
        connect_args={"check_same_thread": False},
    )
    testing_session_local = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    monkeypatch.setattr(server, "SessionLocal", testing_session_local)
    return testing_session_local


@pytest.fixture
def seeded_user(test_db):
    db = test_db()
    try:
        return crud.create_user(
            db, UserCreate(email="alice@example.com", password="password123")
        )
    finally:
        db.close()


def test_server_exposes_exactly_one_resource_and_one_tool():
    resources = asyncio.run(server.mcp.list_resources())
    tools = asyncio.run(server.mcp.list_tools())

    assert [str(r.uri) for r in resources] == ["tasks://all"]
    assert [t.name for t in tools] == ["create_task"]


def test_tasks_all_lists_existing_tasks(test_db, seeded_user):
    db = test_db()
    try:
        crud.create_task(db, TaskCreate(title="Buy milk"), owner_id=seeded_user.id)
    finally:
        db.close()

    tasks = json.loads(server.tasks_all())

    assert len(tasks) == 1
    assert tasks[0]["title"] == "Buy milk"
    assert tasks[0]["owner_id"] == seeded_user.id
    assert tasks[0]["completed"] is False


def test_tasks_all_empty_when_no_tasks(test_db):
    assert json.loads(server.tasks_all()) == []


def test_create_task_creates_task_for_existing_user(test_db, seeded_user):
    result = server.create_task(
        title="Write report", owner_email="alice@example.com", description="Q3 report"
    )

    assert result["title"] == "Write report"
    assert result["description"] == "Q3 report"
    assert result["owner_id"] == seeded_user.id
    assert result["completed"] is False

    tasks = json.loads(server.tasks_all())
    assert any(t["title"] == "Write report" for t in tasks)


def test_create_task_unknown_owner_raises_clear_error(test_db):
    with pytest.raises(ValueError, match="No user found with email"):
        server.create_task(title="X", owner_email="nobody@example.com")
