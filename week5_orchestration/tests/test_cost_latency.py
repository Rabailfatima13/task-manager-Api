"""Tests demonstrating the Week 5 cost/latency strategy: deterministic
routing costs no extra LLM call, and the new timing/call-count utilities
work as documented in COST_LATENCY_STRATEGY.md.
"""

import agent.tools.web_search as web_search_module
from agent.hooks import HookManager
from agent.memory import SessionMemory

from week5_orchestration.agents.research_worker import make_research_worker
from week5_orchestration.agents.supervisor import Supervisor, choose_worker
from week5_orchestration.agents.task_worker import make_task_worker
from week5_orchestration.agents.tracing import LLMCallCounter, TraceCollector, TracingHookManager


def tool_use_response(name, input_, id_="t"):
    return {
        "content": [{"type": "tool_use", "id": id_, "name": name, "input": input_}],
        "stop_reason": "tool_use",
    }


def text_response(text):
    return {"content": [{"type": "text", "text": text}], "stop_reason": "end_turn"}


def test_llm_call_counter_counts_each_invocation():
    counter = LLMCallCounter(lambda **_kwargs: "result")

    counter(x=1)
    counter(x=2)
    counter(x=3)

    assert counter.call_count == 3


def test_choose_worker_is_a_plain_function_with_no_llm_dependency():
    # choose_worker doesn't accept (or need) a complete_fn at all -- routing
    # is deterministic Python, provably independent of any LLM call.
    assert choose_worker("Create a task called Finish Week 5") == "task"
    assert choose_worker("Search the web for MCP") == "research"


def test_supervisor_routing_adds_no_extra_llm_call_beyond_the_chosen_worker(
    monkeypatch, tmp_path
):
    """Both workers share one counted complete_fn. Only the chosen worker's
    own ReAct steps should increment it -- routing itself must cost zero."""
    monkeypatch.setattr(
        web_search_module,
        "_search_duckduckgo",
        lambda query, max_results: [{"title": "MCP", "snippet": "s", "url": "u"}],
    )

    responses = [tool_use_response("web_search", {"query": "MCP"}), text_response("It's a protocol.")]

    def fake_complete(**_kwargs):
        return responses.pop(0)

    counter = LLMCallCounter(fake_complete)

    research_worker = make_research_worker(
        memory=SessionMemory(),
        hooks=HookManager(log_path=tmp_path / "research.log"),
        complete_fn=counter,
    )
    task_worker = make_task_worker(
        database_url=f"sqlite:///{tmp_path / 'unused.db'}",
        owner_email="nobody@example.com",
        memory=SessionMemory(),
        hooks=HookManager(log_path=tmp_path / "task.log"),
        complete_fn=counter,
    )
    supervisor = Supervisor(research_worker=research_worker, task_worker=task_worker)

    outcome = supervisor.handle("Search the web for MCP")

    assert outcome["worker"] == "research"
    # Exactly the research worker's own 2 ReAct steps (tool_use, then final
    # text) -- no separate LLM call was made to decide routing, and the
    # task worker (never dispatched) made none either.
    assert counter.call_count == 2


def test_trace_event_captures_duration(monkeypatch, tmp_path):
    monkeypatch.setattr(
        web_search_module,
        "_search_duckduckgo",
        lambda query, max_results: [{"title": "MCP", "snippet": "s", "url": "u"}],
    )
    responses = [tool_use_response("web_search", {"query": "MCP"}), text_response("It's a protocol.")]

    collector = TraceCollector()
    worker = make_research_worker(
        memory=SessionMemory(),
        hooks=TracingHookManager(
            agent_name="ResearchWorker", collector=collector, log_path=tmp_path / "research.log"
        ),
        complete_fn=lambda **_kwargs: responses.pop(0),
    )

    worker.run("Search the web for MCP")

    assert len(collector.events) == 1
    event = collector.events[0]
    assert event.started_at is not None
    assert event.completed_at is not None
    assert event.duration_ms is not None
    assert event.duration_ms >= 0
