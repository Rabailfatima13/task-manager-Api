"""Tests for structured output + validation (guardrails) on the
Supervisor's result."""

import agent.tools.web_search as web_search_module
import pytest
from agent.memory import SessionMemory
from pydantic import ValidationError

from week5_orchestration.agents.research_worker import make_research_worker
from week5_orchestration.agents.schemas import (
    ResultStatus,
    SupervisorOutputValidationError,
    SupervisorResult,
    WorkerName,
)
from week5_orchestration.agents.supervisor import Supervisor, validate_supervisor_result
from week5_orchestration.agents.tracing import TraceCollector, TracingHookManager


def tool_use_response(name, input_, id_="t"):
    return {
        "content": [{"type": "tool_use", "id": id_, "name": name, "input": input_}],
        "stop_reason": "tool_use",
    }


def text_response(text):
    return {"content": [{"type": "text", "text": text}], "stop_reason": "end_turn"}


class FakeWorker:
    def __init__(self, reply: str) -> None:
        self.reply = reply

    def run(self, user_input: str, **_kwargs) -> str:
        return self.reply


# ---- 1. Valid structured output ----


def test_valid_structured_output_passes_validation():
    result = validate_supervisor_result(
        {"worker": "research", "status": "success", "tool_used": "web_search", "result": "answer"}
    )

    assert isinstance(result, SupervisorResult)
    assert result.worker == WorkerName.research
    assert result.status == ResultStatus.success
    assert result.tool_used == "web_search"
    assert result.result == "answer"


def test_valid_structured_output_allows_no_tool_used():
    result = validate_supervisor_result(
        {"worker": "task", "status": "success", "tool_used": None, "result": "done"}
    )
    assert result.tool_used is None


# ---- 2. Invalid structured output (guardrails) ----


@pytest.mark.parametrize(
    "raw,reason",
    [
        ({"status": "success", "tool_used": None, "result": "x"}, "missing required field 'worker'"),
        ({"worker": "research", "tool_used": None, "result": "x"}, "missing required field 'status'"),
        ({"worker": "research", "status": "success", "tool_used": None}, "missing required field 'result'"),
        (
            {"worker": "not-a-real-worker", "status": "success", "tool_used": None, "result": "x"},
            "invalid enum value for worker",
        ),
        (
            {"worker": "research", "status": "not-a-real-status", "tool_used": None, "result": "x"},
            "invalid enum value for status",
        ),
        (
            {"worker": "research", "status": "success", "tool_used": None, "result": 12345},
            "incorrect type for result (int instead of str)",
        ),
        (
            {
                "worker": "research",
                "status": "success",
                "tool_used": None,
                "result": "x",
                "unexpected_field": "should not be allowed",
            },
            "malformed/extra field",
        ),
    ],
)
def test_invalid_structured_output_is_rejected(raw, reason):
    with pytest.raises((ValidationError, SupervisorOutputValidationError)):
        validate_supervisor_result(raw)


# ---- 3. Validation failure is recorded in tracing, and never silently continues ----


def test_validation_failure_raises_and_is_traced():
    collector = TraceCollector()
    bad_raw = {"worker": "not-a-real-worker", "status": "success", "tool_used": None, "result": "x"}

    with pytest.raises(SupervisorOutputValidationError):
        validate_supervisor_result(bad_raw, trace_collector=collector)

    assert len(collector.events) == 1
    event = collector.events[0]
    assert event.agent == "Supervisor"
    assert event.tool == "output_validation"
    assert event.status == "error"
    assert event.error is not None


# ---- 4. Existing supervisor behavior: routing/dispatch unchanged ----


def test_supervisor_still_routes_correctly_and_returns_validated_result():
    research = FakeWorker("Here's what I found.")
    task = FakeWorker("Task created.")
    supervisor = Supervisor(research_worker=research, task_worker=task)

    outcome = supervisor.handle("Search the web for MCP")

    assert outcome["worker"] == "research"
    assert outcome["result"] == "Here's what I found."
    assert outcome["status"] == "success"
    assert outcome["tool_used"] is None  # no trace_collector wired in -> honestly unknown


# ---- 5. Existing tracing compatibility: Supervisor derives status/tool_used from real trace events ----


def test_supervisor_derives_tool_used_and_status_from_shared_trace_collector(monkeypatch, tmp_path):
    monkeypatch.setattr(
        web_search_module,
        "_search_duckduckgo",
        lambda query, max_results: [{"title": "MCP", "snippet": "s", "url": "u"}],
    )

    collector = TraceCollector()
    responses = [tool_use_response("web_search", {"query": "MCP"}), text_response("It's a protocol.")]
    research_worker = make_research_worker(
        memory=SessionMemory(),
        hooks=TracingHookManager(
            agent_name="ResearchWorker", collector=collector, log_path=tmp_path / "research.log"
        ),
        complete_fn=lambda **_kwargs: responses.pop(0),
    )
    task_worker = FakeWorker("unused")
    supervisor = Supervisor(
        research_worker=research_worker, task_worker=task_worker, trace_collector=collector
    )

    outcome = supervisor.handle("Search the web for MCP")

    assert outcome["worker"] == "research"
    assert outcome["status"] == "success"
    assert outcome["tool_used"] == "web_search"  # derived from the real trace event, not guessed
    assert len(collector.events) == 1
