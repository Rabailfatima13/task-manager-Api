"""Tests for the multi-agent tracing layer (TraceCollector/TracingHookManager)."""

import agent.tools.web_search as web_search_module
import pytest
from agent.memory import SessionMemory
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import crud
from app.database import Base
from app.schemas import UserCreate
from week5_orchestration.agents.research_worker import make_research_worker
from week5_orchestration.agents.supervisor import Supervisor
from week5_orchestration.agents.task_worker import make_task_worker
from week5_orchestration.agents.tracing import TraceCollector, TracingHookManager


def tool_use_response(name, input_, id_="t"):
    return {
        "content": [{"type": "tool_use", "id": id_, "name": name, "input": input_}],
        "stop_reason": "tool_use",
    }


def text_response(text):
    return {"content": [{"type": "text", "text": text}], "stop_reason": "end_turn"}


def _fake_complete(responses):
    queue = list(responses)

    def complete(**_kwargs):
        return queue.pop(0)

    return complete


@pytest.fixture
def isolated_database_url(tmp_path):
    database_url = f"sqlite:///{tmp_path / 'tracing_test.db'}"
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
            session, UserCreate(email="dana@example.com", password="password123")
        )
        return user.email
    finally:
        session.close()
        engine.dispose()


def test_research_worker_tool_call_is_traced(monkeypatch, tmp_path):
    monkeypatch.setattr(
        web_search_module,
        "_search_duckduckgo",
        lambda query, max_results: [
            {"title": "MCP", "snippet": "a protocol", "url": "https://modelcontextprotocol.io"}
        ],
    )

    collector = TraceCollector()
    worker = make_research_worker(
        memory=SessionMemory(),
        hooks=TracingHookManager(
            agent_name="ResearchWorker", collector=collector, log_path=tmp_path / "research.log"
        ),
        complete_fn=_fake_complete(
            [tool_use_response("web_search", {"query": "MCP"}), text_response("MCP is a protocol.")]
        ),
    )

    result = worker.run("Search the web for MCP")

    assert result == "MCP is a protocol."
    assert len(collector.events) == 1
    event = collector.events[0]
    assert event.agent == "ResearchWorker"
    assert event.tool == "web_search"
    assert event.arguments == {"query": "MCP"}
    assert event.status == "success"
    assert event.timestamp
    assert "MCP" in event.result
    assert event.error is None


def test_task_worker_create_task_call_is_traced(tmp_path, isolated_database_url, seeded_user_email):
    collector = TraceCollector()
    worker = make_task_worker(
        database_url=isolated_database_url,
        owner_email=seeded_user_email,
        memory=SessionMemory(),
        hooks=TracingHookManager(
            agent_name="TaskWorker", collector=collector, log_path=tmp_path / "task.log"
        ),
        complete_fn=_fake_complete(
            [
                tool_use_response("create_task", {"title": "Finish Week 5"}),
                text_response("Task created."),
            ]
        ),
    )

    result = worker.run("Create a task called Finish Week 5")

    assert result == "Task created."
    assert len(collector.events) == 1
    event = collector.events[0]
    assert event.agent == "TaskWorker"
    assert event.tool == "create_task"
    assert event.arguments == {"title": "Finish Week 5"}
    assert event.status == "success"
    assert "Finish Week 5" in event.result


def test_failed_tool_call_is_traced_with_error_status(tmp_path, isolated_database_url):
    """No user is seeded in this DB, so create_task genuinely fails --
    a real failure through the real MCP round trip, not a faked trace entry.
    """
    collector = TraceCollector()
    worker = make_task_worker(
        database_url=isolated_database_url,
        owner_email="nobody@example.com",
        memory=SessionMemory(),
        hooks=TracingHookManager(
            agent_name="TaskWorker", collector=collector, log_path=tmp_path / "task.log"
        ),
        complete_fn=_fake_complete(
            [
                tool_use_response("create_task", {"title": "X"}),
                text_response("Could not create the task."),
            ]
        ),
    )

    worker.run("Create a task called X")

    assert len(collector.events) == 1
    event = collector.events[0]
    assert event.status == "error"
    assert event.result is None
    assert "No user found with email" in event.error


def test_multiple_tool_calls_produce_separate_ordered_trace_entries(monkeypatch, tmp_path):
    monkeypatch.setattr(
        web_search_module,
        "_search_duckduckgo",
        lambda query, max_results: [{"title": query, "snippet": "s", "url": "u"}],
    )

    collector = TraceCollector()
    worker = make_research_worker(
        memory=SessionMemory(),
        hooks=TracingHookManager(
            agent_name="ResearchWorker", collector=collector, log_path=tmp_path / "research.log"
        ),
        complete_fn=_fake_complete(
            [
                tool_use_response("web_search", {"query": "first query"}),
                tool_use_response("web_search", {"query": "second query"}),
                text_response("Done."),
            ]
        ),
    )

    worker.run("Look up two things")

    assert len(collector.events) == 2
    assert collector.events[0].arguments == {"query": "first query"}
    assert collector.events[1].arguments == {"query": "second query"}


def test_shared_collector_traces_both_workers_via_supervisor(
    monkeypatch, tmp_path, isolated_database_url, seeded_user_email
):
    """The whole-graph scenario: one TraceCollector shared by both workers,
    driven through the Supervisor, ends up with events from both agents."""
    monkeypatch.setattr(
        web_search_module,
        "_search_duckduckgo",
        lambda query, max_results: [{"title": "MCP", "snippet": "s", "url": "u"}],
    )

    collector = TraceCollector()
    research_worker = make_research_worker(
        memory=SessionMemory(),
        hooks=TracingHookManager(
            agent_name="ResearchWorker", collector=collector, log_path=tmp_path / "research.log"
        ),
        complete_fn=_fake_complete(
            [tool_use_response("web_search", {"query": "MCP"}), text_response("It's a protocol.")]
        ),
    )
    task_worker = make_task_worker(
        database_url=isolated_database_url,
        owner_email=seeded_user_email,
        memory=SessionMemory(),
        hooks=TracingHookManager(
            agent_name="TaskWorker", collector=collector, log_path=tmp_path / "task.log"
        ),
        complete_fn=_fake_complete(
            [
                tool_use_response("create_task", {"title": "Finish Week 5"}),
                text_response("Task created."),
            ]
        ),
    )
    supervisor = Supervisor(research_worker=research_worker, task_worker=task_worker)

    supervisor.handle("Search the web for MCP")
    supervisor.handle("Create a task called Finish Week 5")

    assert [e.agent for e in collector.events] == ["ResearchWorker", "TaskWorker"]
    assert [e.tool for e in collector.events] == ["web_search", "create_task"]
    assert all(e.status == "success" for e in collector.events)
