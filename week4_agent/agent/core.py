from collections.abc import Callable

from . import tools as _tools_pkg
from .hooks import HookManager
from .llm import DEFAULT_MODEL, create_completion
from .memory import SessionMemory
from .tools import (  # noqa: F401  (self-register on import)
    Tool,
    file_reader,
    web_search,
)

SYSTEM_PROMPT = (
    "You are a research agent. You can search the web, read local .txt/.pdf "
    "files, and remember facts across the conversation. Think step by step: "
    "call tools when you need information you don't already have, use "
    "remembered facts when relevant, and only give a final answer once you "
    "have enough information."
)


class Agent:
    """Planner/executor loop: asks the configured LLM what to do next, executes
    any tool it requests, feeds the result back, and repeats until it gives a
    final answer (a hand-rolled ReAct loop using native tool/function calling).

    The LLM call itself goes through agent.llm.create_completion, which hides
    whether the backend is Claude or an OpenAI-compatible provider like Groq —
    this class only ever deals with the normalized {"content", "stop_reason"}
    shape, so switching providers doesn't touch this file.
    """

    def __init__(
        self,
        memory: SessionMemory | None = None,
        hooks: HookManager | None = None,
        model: str = DEFAULT_MODEL,
        complete_fn: Callable[..., dict] = create_completion,
        tools: list[Tool] | None = None,
        system_prompt: str | None = None,
    ) -> None:
        self.memory = memory or SessionMemory()
        self.hooks = hooks or HookManager()
        self.model = model
        self.complete_fn = complete_fn
        self.system_prompt = system_prompt or SYSTEM_PROMPT
        source_tools = tools if tools is not None else _tools_pkg.all_tools()
        self._tools: dict[str, Tool] = {t.name: t for t in source_tools}
        self._register_memory_tool()

    def _register_memory_tool(self) -> None:
        self._tools["remember_fact"] = Tool(
            name="remember_fact",
            description=(
                "Save an important fact to session memory so it can be "
                "recalled later in this conversation."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "key": {
                        "type": "string",
                        "description": "Short label for the fact",
                    },
                    "value": {
                        "type": "string",
                        "description": "The fact to remember",
                    },
                },
                "required": ["key", "value"],
            },
            run=lambda key, value: self._remember(key, value),
        )

    def _remember(self, key: str, value: str) -> str:
        self.memory.remember(key, value)
        return f"Remembered: {key} = {value}"

    def _system_prompt(self) -> str:
        facts = self.memory.facts_summary()
        return f"{self.system_prompt}\n\nFacts remembered so far this session:\n{facts}"

    def _execute_tool(self, name: str, tool_input: dict, tool_use_id: str) -> dict:
        self.hooks.before(name, tool_input)
        tool = self._tools.get(name)
        success = True
        try:
            if tool is None:
                output = f"Error: unknown tool '{name}'"
                success = False
            else:
                output = tool.run(**tool_input)
        except Exception as exc:  # noqa: BLE001 - surface tool failures back to the model
            output = f"Error running tool '{name}': {exc}"
            success = False
        self.hooks.after(name, tool_input, output, success=success)
        return {"tool_use_id": tool_use_id, "content": str(output)}

    def run(self, user_input: str, max_steps: int = 6) -> str:
        self.memory.add_user_message(user_input)
        messages = list(self.memory.history)

        for _ in range(max_steps):
            response = self.complete_fn(
                messages=messages,
                system=self._system_prompt(),
                tools=list(self._tools.values()),
                model=self.model,
            )
            messages.append({"role": "assistant", "content": response["content"]})

            if response["stop_reason"] != "tool_use":
                final_text = "".join(
                    block["text"]
                    for block in response["content"]
                    if block["type"] == "text"
                )
                self.memory.add_assistant_message(final_text)
                return final_text

            tool_results = [
                self._execute_tool(block["name"], block["input"], block["id"])
                for block in response["content"]
                if block["type"] == "tool_use"
            ]
            messages.append({"role": "tool_results", "results": tool_results})

        return "Reached max reasoning steps without a final answer."
