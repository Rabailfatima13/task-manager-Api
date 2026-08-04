from agent.core import Agent
from agent.hooks import HookManager
from agent.memory import SessionMemory


def tool_use_response(name, input_, id_="t"):
    return {
        "content": [{"type": "tool_use", "id": id_, "name": name, "input": input_}],
        "stop_reason": "tool_use",
    }


def text_response(text):
    return {"content": [{"type": "text", "text": text}], "stop_reason": "end_turn"}


def make_agent(responses, log_path):
    hooks = HookManager(log_path=log_path)
    queue = list(responses)

    def fake_complete(**kwargs):
        return queue.pop(0)

    return Agent(memory=SessionMemory(), hooks=hooks, complete_fn=fake_complete)


def test_agent_executes_tool_then_returns_final_answer(tmp_path):
    tool_call = tool_use_response(
        "remember_fact", {"key": "favorite_language", "value": "Rust"}
    )
    final = text_response("Got it, I'll remember that.")

    agent = make_agent([tool_call, final], tmp_path / "tool_calls.log")
    reply = agent.run("Remember that my favorite language is Rust.")

    assert reply == "Got it, I'll remember that."
    assert agent.memory.facts["favorite_language"] == "Rust"


def test_agent_stops_after_max_steps_without_final_answer(tmp_path):
    tool_call = tool_use_response("remember_fact", {"key": "a", "value": "b"})
    # every step requests another tool call, never finishing
    agent = make_agent([tool_call, tool_call, tool_call], tmp_path / "tool_calls.log")

    reply = agent.run("loop forever", max_steps=3)

    assert reply == "Reached max reasoning steps without a final answer."


def test_agent_logs_tool_calls_via_hooks(tmp_path):
    log_path = tmp_path / "tool_calls.log"
    tool_call = tool_use_response("remember_fact", {"key": "a", "value": "b"})
    final = text_response("done")

    agent = make_agent([tool_call, final], log_path)
    agent.run("remember something")

    log_contents = log_path.read_text(encoding="utf-8")
    assert "CALL" in log_contents and "remember_fact" in log_contents
    assert "RESULT" in log_contents
