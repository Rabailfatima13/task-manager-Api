"""Structured tracing for tool calls across the multi-agent graph.

Extends Week 4's `HookManager` (agent/hooks.py) rather than replacing it:
`TracingHookManager` keeps `before()`/`after()`'s existing text-log behavior
completely unchanged (Week 4's log format and tests are untouched), and
additionally records one structured `TraceEvent` per tool call into a shared
`TraceCollector`, tagged with which agent/worker made the call. This
observes tool execution through the existing hook attachment point -- it
does not re-implement or duplicate Agent._execute_tool's tool-calling logic.

Note on scope: a TraceEvent captures a worker's call to one of *its own*
tools (e.g. TaskWorker calling create_task) and that tool's outcome. When a
tool's implementation happens to talk to the MCP server internally (as
create_task does, via mcp_client), that MCP protocol exchange itself is not
separately instrumented here -- only the agent-side call/result is traced.
"""

import datetime
from dataclasses import dataclass
from typing import Any

from agent.hooks import HookManager


@dataclass
class TraceEvent:
    """One traced tool invocation."""

    timestamp: str
    agent: str
    tool: str
    arguments: dict[str, Any]
    status: str  # "success" or "error"
    result: str | None = None
    error: str | None = None
    # Wall-clock timing around the tool call (not the whole LLM step) --
    # this is what's actually measurable today; see COST_LATENCY_STRATEGY.md
    # for why token counts aren't captured here.
    started_at: str | None = None
    completed_at: str | None = None
    duration_ms: float | None = None


class TraceCollector:
    """An ordered, in-memory list of TraceEvents, shared across every
    agent/worker that's given a TracingHookManager pointing at it."""

    def __init__(self) -> None:
        self.events: list[TraceEvent] = []

    def record(self, event: TraceEvent) -> None:
        self.events.append(event)

    def as_dicts(self) -> list[dict[str, Any]]:
        return [vars(e) for e in self.events]

    def clear(self) -> None:
        self.events.clear()


class TracingHookManager(HookManager):
    """A HookManager that also records a structured TraceEvent per tool
    call, in addition to (not instead of) Week 4's existing text logging."""

    def __init__(self, agent_name: str, collector: TraceCollector, log_path=None) -> None:
        super().__init__(log_path=log_path)
        self.agent_name = agent_name
        self.collector = collector
        # Agent._execute_tool calls before() then after() sequentially for a
        # single in-flight tool call per Agent instance -- never overlapping
        # or interleaved -- so one pending timestamp is sufficient.
        self._pending_started_at: datetime.datetime | None = None

    def before(self, tool_name: str, tool_input: dict) -> None:
        super().before(tool_name, tool_input)
        self._pending_started_at = datetime.datetime.now()

    def after(
        self, tool_name: str, tool_input: dict, output: Any, success: bool = True
    ) -> None:
        super().after(tool_name, tool_input, output, success=success)
        completed_at = datetime.datetime.now()
        started_at = self._pending_started_at or completed_at
        self._pending_started_at = None
        duration_ms = round((completed_at - started_at).total_seconds() * 1000, 1)

        event = TraceEvent(
            timestamp=completed_at.isoformat(timespec="seconds"),
            agent=self.agent_name,
            tool=tool_name,
            arguments=dict(tool_input),
            status="success" if success else "error",
            result=str(output) if success else None,
            error=None if success else str(output),
            started_at=started_at.isoformat(timespec="milliseconds"),
            completed_at=completed_at.isoformat(timespec="milliseconds"),
            duration_ms=duration_ms,
        )
        self.collector.record(event)


class LLMCallCounter:
    """Wraps a `complete_fn` (e.g. `create_completion`, or a test double) to
    count how many times it's actually invoked, without changing its
    behavior. Exists to make claims like "routing added zero LLM calls"
    checkable -- not to do token accounting (see COST_LATENCY_STRATEGY.md
    for why token counts aren't measured)."""

    def __init__(self, complete_fn) -> None:
        self._complete_fn = complete_fn
        self.call_count = 0

    def __call__(self, **kwargs):
        self.call_count += 1
        return self._complete_fn(**kwargs)
