from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

Runner = Callable[..., str]


@dataclass
class Tool:
    """A single callable skill/plugin the agent can invoke.

    input_schema follows the JSON-schema shape used by both Anthropic's and
    OpenAI's function/tool-calling APIs, so a tool defined here needs no
    changes to work with either provider.
    """

    name: str
    description: str
    input_schema: dict[str, Any]
    run: Runner


_REGISTRY: dict[str, Tool] = {}


def register(tool: Tool) -> None:
    _REGISTRY[tool.name] = tool


def get_tool(name: str) -> Tool | None:
    return _REGISTRY.get(name)


def all_tools() -> list[Tool]:
    return list(_REGISTRY.values())
