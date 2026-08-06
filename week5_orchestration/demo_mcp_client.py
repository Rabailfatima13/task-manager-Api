"""Manual, human-readable demonstration of an MCP client talking to the
task-manager MCP server over the real MCP protocol (stdio transport).

Run from the repo root:
    python -m week5_orchestration.demo_mcp_client

Spawns the server as a subprocess against an isolated, throwaway SQLite
database seeded with one demo user (so this is self-contained and doesn't
touch the app's real tasks.db), then walks through: connect -> discover
resource -> discover tool -> read tasks://all (empty) -> call create_task ->
read tasks://all again (task now present).
"""

import asyncio
import tempfile
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import crud
from app.database import Base
from app.schemas import UserCreate
from week5_orchestration.mcp_client import client as mcp_client

DEMO_EMAIL = "demo@example.com"


def _seed_demo_db(database_url: str) -> None:
    engine = create_engine(database_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    session = sessionmaker(bind=engine)()
    try:
        crud.create_user(session, UserCreate(email=DEMO_EMAIL, password="password123"))
    finally:
        session.close()
        engine.dispose()


async def main() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp_dir:
        database_url = f"sqlite:///{Path(tmp_dir) / 'demo.db'}"
        _seed_demo_db(database_url)

        async with mcp_client.connect(database_url=database_url) as session:
            print("[1] Connected to MCP server 'task-manager'.")

            resources = await mcp_client.list_task_resource_uris(session)
            print(f"[2] Discovered resource(s): {resources}")

            tools = await mcp_client.list_tool_names(session)
            print(f"[3] Discovered tool(s): {tools}")

            before = await mcp_client.read_all_tasks(session)
            print(f"[4] tasks://all before create_task: {before}")

            created = await mcp_client.create_task(
                session,
                title="Buy milk",
                owner_email=DEMO_EMAIL,
                description="From the MCP client demo",
            )
            print(f"[5] create_task result: {created}")

            after = await mcp_client.read_all_tasks(session)
            print(f"[6] tasks://all after create_task: {after}")

            assert any(t["title"] == "Buy milk" for t in after)
            print("\nDone: the task created via the 'create_task' tool is now visible via the 'tasks://all' resource.")


if __name__ == "__main__":
    asyncio.run(main())
