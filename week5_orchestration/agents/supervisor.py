"""Supervisor: routes a user request to exactly one narrowly-scoped worker
(ResearchWorker or TaskWorker) and returns its result. The supervisor holds
no tools of its own -- it only decides *who* handles a request, it never
does the worker's job itself.

Routing here is a small, deterministic keyword heuristic on purpose (see
COST_LATENCY_STRATEGY.md for why): a routing decision doesn't justify an
LLM call for two coarse categories.

The worker's own natural-language answer stays plain text -- forcing the
ReAct loop's final synthesis into JSON would mean changing week4_agent's
LLM plumbing, which this step doesn't touch. What *is* structured and
validated is the Supervisor's own result envelope (which worker handled
the request, whether it succeeded, which tool it used, and the answer),
since that's what calling code actually consumes programmatically.
"""

import datetime
from collections.abc import Callable

from agent.core import Agent
from pydantic import ValidationError

from .schemas import ResultStatus, SupervisorOutputValidationError, SupervisorResult
from .tracing import TraceCollector, TraceEvent

TASK_KEYWORDS = ("task", "todo", "to-do")


def choose_worker(user_request: str) -> str:
    """Return "task" if the request looks like a task-management request,
    otherwise "research" (the default for general/knowledge requests)."""
    text = user_request.lower()
    if any(keyword in text for keyword in TASK_KEYWORDS):
        return "task"
    return "research"


def validate_supervisor_result(
    raw: dict, trace_collector: TraceCollector | None = None
) -> SupervisorResult:
    """Validate a raw {worker, status, tool_used, result} dict into a
    SupervisorResult, enforcing the guardrails: required fields present,
    correct types, valid enum values, no unexpected/malformed extra fields.

    Never silently continues on failure -- raises
    SupervisorOutputValidationError -- and records the failure as a trace
    event if a collector is given, so a bad structured output is visible in
    the same place every other tool-call failure is.
    """
    try:
        return SupervisorResult.model_validate(raw)
    except ValidationError as exc:
        if trace_collector is not None:
            trace_collector.record(
                TraceEvent(
                    timestamp=datetime.datetime.now().isoformat(timespec="seconds"),
                    agent="Supervisor",
                    tool="output_validation",
                    arguments=raw if isinstance(raw, dict) else {"raw": str(raw)},
                    status="error",
                    error=str(exc),
                )
            )
        raise SupervisorOutputValidationError(str(exc)) from exc


class Supervisor:
    def __init__(
        self,
        research_worker: Agent,
        task_worker: Agent,
        route_fn: Callable[[str], str] = choose_worker,
        trace_collector: TraceCollector | None = None,
    ) -> None:
        self._workers = {"research": research_worker, "task": task_worker}
        self._route_fn = route_fn
        self._trace_collector = trace_collector

    def handle(self, user_request: str) -> dict:
        """Route the request to a worker, run it, and return a validated
        {"worker", "status", "tool_used", "result"} dict (see schemas.py).

        `tool_used`/`status` are derived from real trace events recorded
        during this call (when a trace_collector was given at construction
        time) -- never guessed. Without a trace_collector, `tool_used` is
        honestly None and `status` reflects only whether worker.run() raised.
        """
        worker_name = self._route_fn(user_request)
        worker = self._workers.get(worker_name)
        if worker is None:
            raise ValueError(f"Unknown worker '{worker_name}'")

        events_before = len(self._trace_collector.events) if self._trace_collector else 0
        result_text = worker.run(user_request)
        new_events = (
            self._trace_collector.events[events_before:] if self._trace_collector else []
        )

        status = (
            ResultStatus.error
            if any(event.status == "error" for event in new_events)
            else ResultStatus.success
        )
        tool_used = new_events[-1].tool if new_events else None

        raw = {
            "worker": worker_name,
            "status": status,
            "tool_used": tool_used,
            "result": result_text,
        }
        validated = validate_supervisor_result(raw, trace_collector=self._trace_collector)
        # mode="json" coerces the WorkerName/ResultStatus enums to their
        # plain string values (e.g. "research", not "WorkerName.research"),
        # matching the dict shape callers already expect from before this
        # step and keeping outcome["worker"] == "research"-style checks and
        # plain printing/serialization straightforward.
        return validated.model_dump(mode="json")
