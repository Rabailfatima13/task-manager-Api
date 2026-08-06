"""Manual demonstration of the Supervisor routing real requests to two
different, narrowly-scoped worker agents.

Run from the repo root (needs week4_agent/.env configured, same as Week 4's
own demo -- a real LLM call is made for each worker's reasoning):
    python -m week5_orchestration.demo_multi_agent

Uses an isolated, throwaway SQLite database seeded with one demo user (so
this never touches the app's real tasks.db), then sends one research-type
request and one task-management request through the same Supervisor and
shows which worker handled each and what it returned.
"""

import asyncio
import tempfile
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import crud
from app.database import Base
from app.schemas import UserCreate
from week5_orchestration.agents.research_worker import make_research_worker
from week5_orchestration.agents.supervisor import Supervisor
from week5_orchestration.agents.task_worker import make_task_worker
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


async def _print_tasks(database_url: str) -> None:
    async with mcp_client.connect(database_url=database_url) as session:
        tasks = await mcp_client.read_all_tasks(session)
        print(f"tasks://all now shows: {tasks}")


def main() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp_dir:
        database_url = f"sqlite:///{Path(tmp_dir) / 'demo.db'}"
        _seed_demo_db(database_url)

        supervisor = Supervisor(
            research_worker=make_research_worker(),
            task_worker=make_task_worker(database_url=database_url, owner_email=DEMO_EMAIL),
        )

        print("=== Research request ===")
        research_request = "Search the web for what the Model Context Protocol (MCP) is."
        outcome = supervisor.handle(research_request)
        print(f"Request : {research_request}")
        print(f"Routed to: {outcome['worker']} worker")
        print(f"Result  : {outcome['result']}\n")

        print("=== Task request ===")
        task_request = "Create a task called 'Finish Week 5' with description 'Wrap up the multi-agent requirement'."
        outcome = supervisor.handle(task_request)
        print(f"Request : {task_request}")
        print(f"Routed to: {outcome['worker']} worker")
        print(f"Result  : {outcome['result']}\n")

        asyncio.run(_print_tasks(database_url))


if __name__ == "__main__":
    main()
