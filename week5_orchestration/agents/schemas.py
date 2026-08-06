"""Structured, validated output for the Supervisor's result.

Only the Supervisor's final result is structured here -- each worker's own
natural-language answer stays plain text (the `result` field below). See
supervisor.py's module docstring for why the ReAct loop's own output isn't
forced into JSON. This models *the outcome of routing + running a worker*,
which is what calling code actually needs to consume programmatically.
"""

from enum import Enum

from pydantic import BaseModel, ConfigDict


class WorkerName(str, Enum):
    research = "research"
    task = "task"


class ResultStatus(str, Enum):
    success = "success"
    error = "error"


class SupervisorResult(BaseModel):
    """Validated result of one Supervisor.handle() call."""

    model_config = ConfigDict(extra="forbid")

    worker: WorkerName
    status: ResultStatus
    tool_used: str | None = None
    result: str


class SupervisorOutputValidationError(RuntimeError):
    """Raised when the Supervisor's own constructed result fails validation.

    Should not happen in normal operation (the Supervisor builds the raw
    dict itself from known values) -- this guards against a future bug, a
    custom route_fn, or a malformed dict from elsewhere ever reaching a
    caller unvalidated.
    """
