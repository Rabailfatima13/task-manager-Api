"""Tests that each worker's tool set is narrow and isolated from the other's."""

from week5_orchestration.agents.research_worker import make_research_worker
from week5_orchestration.agents.task_worker import make_task_worker


def test_research_worker_has_only_web_search_and_memory_tools():
    worker = make_research_worker()

    tool_names = set(worker._tools)

    assert "web_search" in tool_names
    assert "create_task" not in tool_names
    # remember_fact is auto-registered by Agent itself (Week 4 behavior,
    # unrelated to worker-specific tool scoping) -- the point being tested
    # is that no *task* capability leaked in.
    assert tool_names == {"web_search", "remember_fact"}


def test_task_worker_has_only_create_task_and_memory_tools():
    worker = make_task_worker(
        database_url="sqlite:///./unused-for-this-test.db",
        owner_email="nobody@example.com",
    )

    tool_names = set(worker._tools)

    assert "create_task" in tool_names
    assert "web_search" not in tool_names
    assert tool_names == {"create_task", "remember_fact"}


def test_research_and_task_worker_tool_sets_are_disjoint_except_shared_memory_tool():
    research = make_research_worker()
    task = make_task_worker(
        database_url="sqlite:///./unused-for-this-test.db",
        owner_email="nobody@example.com",
    )

    research_only = set(research._tools) - {"remember_fact"}
    task_only = set(task._tools) - {"remember_fact"}

    assert research_only.isdisjoint(task_only)
