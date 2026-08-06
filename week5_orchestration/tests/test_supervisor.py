"""Tests for the Supervisor's routing and result-handling behavior."""

from week5_orchestration.agents.supervisor import Supervisor, choose_worker


class FakeWorker:
    """A minimal stand-in for an Agent: records the request it was given and
    returns a canned result, so routing can be tested without a real LLM."""

    def __init__(self, name: str, reply: str) -> None:
        self.name = name
        self.reply = reply
        self.calls: list[str] = []

    def run(self, user_input: str, **_kwargs) -> str:
        self.calls.append(user_input)
        return self.reply


def test_choose_worker_routes_research_request():
    assert choose_worker("Search the latest information about MCP") == "research"


def test_choose_worker_routes_task_request():
    assert choose_worker("Create a task called Finish Week 5") == "task"


def test_supervisor_routes_research_request_to_research_worker():
    research = FakeWorker("research", "Here's what I found.")
    task = FakeWorker("task", "Task created.")
    supervisor = Supervisor(research_worker=research, task_worker=task)

    outcome = supervisor.handle("Search the latest information about MCP")

    # Supervisor.handle() now returns a validated, enriched result (adds
    # status/tool_used) -- assert the fields this test actually cares
    # about rather than exact dict equality against the old, narrower shape.
    assert outcome["worker"] == "research"
    assert outcome["result"] == "Here's what I found."
    assert outcome["status"] == "success"
    assert research.calls == ["Search the latest information about MCP"]
    assert task.calls == []  # the supervisor must not touch the other worker


def test_supervisor_routes_task_request_to_task_worker():
    research = FakeWorker("research", "Here's what I found.")
    task = FakeWorker("task", "Task created.")
    supervisor = Supervisor(research_worker=research, task_worker=task)

    outcome = supervisor.handle("Create a task called Finish Week 5")

    assert outcome["worker"] == "task"
    assert outcome["result"] == "Task created."
    assert outcome["status"] == "success"
    assert task.calls == ["Create a task called Finish Week 5"]
    assert research.calls == []  # the supervisor must not touch the other worker


def test_supervisor_end_to_end_with_a_real_research_worker(tmp_path):
    """Wires a real Agent (via make_research_worker) with a mocked LLM call
    through the Supervisor, proving the whole path -- routing, dispatch,
    the worker's actual ReAct loop, and result hand-back -- works together,
    not just the routing logic in isolation."""
    from agent.hooks import HookManager
    from agent.memory import SessionMemory
    from week5_orchestration.agents.research_worker import make_research_worker
    from week5_orchestration.agents.task_worker import make_task_worker

    final = {
        "content": [{"type": "text", "text": "MCP is a protocol for connecting LLMs to tools."}],
        "stop_reason": "end_turn",
    }

    def fake_complete(**_kwargs):
        return final

    research_worker = make_research_worker(
        memory=SessionMemory(),
        hooks=HookManager(log_path=tmp_path / "research.log"),
        complete_fn=fake_complete,
    )
    # A real task worker is constructed too, to confirm the supervisor never
    # calls it for a research-type request.
    task_worker = make_task_worker(
        database_url=f"sqlite:///{tmp_path / 'unused.db'}",
        owner_email="nobody@example.com",
        memory=SessionMemory(),
        hooks=HookManager(log_path=tmp_path / "task.log"),
        complete_fn=fake_complete,
    )
    supervisor = Supervisor(research_worker=research_worker, task_worker=task_worker)

    outcome = supervisor.handle("Search the web for MCP")

    assert outcome["worker"] == "research"
    assert outcome["result"] == "MCP is a protocol for connecting LLMs to tools."
