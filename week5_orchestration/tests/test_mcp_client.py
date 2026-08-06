"""End-to-end tests that drive the MCP server through the real protocol
(client -> stdio transport -> server subprocess), as opposed to
test_mcp_server.py, which calls the server's functions directly in-process.
"""

import asyncio

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import crud
from app.database import Base
from app.schemas import UserCreate
from week5_orchestration.mcp_client import client as mcp_client


@pytest.fixture
def isolated_database_url(tmp_path):
    """An isolated, throwaway SQLite DB (with tables created) that the
    server subprocess is pointed at via DATABASE_URL, so these tests never
    touch the app's real tasks.db / test.db."""
    database_url = f"sqlite:///{tmp_path / 'mcp_client_test.db'}"
    engine = create_engine(database_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    engine.dispose()
    return database_url


@pytest.fixture
def seeded_user_email(isolated_database_url):
    engine = create_engine(
        isolated_database_url, connect_args={"check_same_thread": False}
    )
    session = sessionmaker(bind=engine)()
    try:
        user = crud.create_user(
            session, UserCreate(email="carol@example.com", password="password123")
        )
        return user.email
    finally:
        session.close()
        engine.dispose()


def test_client_can_connect(isolated_database_url):
    async def run():
        async with mcp_client.connect(database_url=isolated_database_url) as session:
            assert session is not None

    asyncio.run(run())


def test_client_discovers_resource(isolated_database_url):
    async def run():
        async with mcp_client.connect(database_url=isolated_database_url) as session:
            return await mcp_client.list_task_resource_uris(session)

    assert asyncio.run(run()) == ["tasks://all"]


def test_client_discovers_tool(isolated_database_url):
    async def run():
        async with mcp_client.connect(database_url=isolated_database_url) as session:
            return await mcp_client.list_tool_names(session)

    assert asyncio.run(run()) == ["create_task"]


def test_client_reads_tasks_all(isolated_database_url):
    async def run():
        async with mcp_client.connect(database_url=isolated_database_url) as session:
            return await mcp_client.read_all_tasks(session)

    assert asyncio.run(run()) == []


def test_client_creates_task_and_retrieves_it(isolated_database_url, seeded_user_email):
    async def run():
        async with mcp_client.connect(database_url=isolated_database_url) as session:
            created = await mcp_client.create_task(
                session,
                title="Write report",
                owner_email=seeded_user_email,
                description="Q3 report",
            )
            after = await mcp_client.read_all_tasks(session)
            return created, after

    created, after = asyncio.run(run())

    assert created["title"] == "Write report"
    assert created["description"] == "Q3 report"
    assert any(t["title"] == "Write report" for t in after)


def test_client_create_task_unknown_owner_surfaces_clear_error(isolated_database_url):
    # The RuntimeError must be caught *inside* the `connect()` context
    # manager: letting it propagate out through stdio_client/ClientSession's
    # anyio task groups would wrap it in an ExceptionGroup during teardown.
    async def run():
        async with mcp_client.connect(database_url=isolated_database_url) as session:
            with pytest.raises(RuntimeError, match="No user found with email"):
                await mcp_client.create_task(
                    session, title="X", owner_email="nobody@example.com"
                )

    asyncio.run(run())
