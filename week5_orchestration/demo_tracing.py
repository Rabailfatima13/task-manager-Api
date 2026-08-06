"""Demonstration of tracing across the multi-agent graph.

Run from the repo root (needs week4_agent/.env configured, same as the
other demos -- real LLM calls, real web search, real MCP tool call):
    python -m week5_orchestration.demo_tracing

Builds a Supervisor with two workers that share one TraceCollector, sends
one research request and one task request through it, then prints the
structured trace collected across both workers.
"""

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
from week5_orchestration.agents.tracing import TraceCollector, TracingHookManager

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


def _run_request(supervisor: Supervisor, worker_label: str, tool_label: str, request: str) -> None:
    print("REQUEST:")
    print(request)
    print()
    print("SUPERVISOR")
    print("  |")
    print("  v")
    print(worker_label)
    print("  |")
    print("  v")
    print(tool_label)
    print()
    try:
        outcome = supervisor.handle(request)
        print(f"(routed to: {outcome['worker']} worker; result: {outcome['result']!r})")
    except Exception as exc:  # noqa: BLE001
        # The configured free-tier LLM provider occasionally fails to format
        # a tool call correctly (a known, pre-existing Week 4 llm.py/model
        # characteristic, not a tracing bug) -- keep the demo going so the
        # trace collected so far (if any) still prints below.
        print(f"(worker run failed: {exc})")
    print()


def _print_trace(collector: TraceCollector) -> None:
    print("TRACE:")
    for event in collector.events:
        print(
            f"[{event.timestamp}] {event.agent} -> {event.tool} -> {event.status} "
            f"({event.duration_ms} ms)"
        )
        if event.status == "success":
            print(f"    arguments={event.arguments} result={event.result}")
        else:
            print(f"    arguments={event.arguments} error={event.error}")
    print()


def main() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp_dir:
        tmp_dir_path = Path(tmp_dir)
        database_url = f"sqlite:///{tmp_dir_path / 'demo.db'}"
        _seed_demo_db(database_url)

        collector = TraceCollector()
        research_worker = make_research_worker(
            hooks=TracingHookManager(
                agent_name="ResearchWorker",
                collector=collector,
                log_path=tmp_dir_path / "research.log",
            ),
        )
        task_worker = make_task_worker(
            database_url=database_url,
            owner_email=DEMO_EMAIL,
            hooks=TracingHookManager(
                agent_name="TaskWorker",
                collector=collector,
                log_path=tmp_dir_path / "task.log",
            ),
        )
        supervisor = Supervisor(
            research_worker=research_worker, task_worker=task_worker, trace_collector=collector
        )

        _run_request(
            supervisor,
            "ResearchWorker",
            "web_search",
            "Search for information about the Model Context Protocol.",
        )
        _run_request(
            supervisor,
            "TaskWorker",
            "create_task -> MCP",
            "Create a task called 'Finish Week 5'.",
        )

        _print_trace(collector)
        print(f"Total traced tool calls across the agent graph: {len(collector.events)}")


if __name__ == "__main__":
    main()
