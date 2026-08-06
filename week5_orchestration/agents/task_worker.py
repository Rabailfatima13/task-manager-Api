"""Task Worker: a narrowly-scoped Agent whose only capability is creating
tasks, via the Week 5 MCP server's `create_task` tool (not a reimplementation
of task-creation logic -- it calls the same MCP tool the client demo uses).
"""

import asyncio
import json
import os

from agent.core import Agent
from agent.tools import Tool

from week5_orchestration.mcp_client import client as mcp_client

SYSTEM_PROMPT = (
    "You are the Task Worker, a narrowly-scoped sub-agent. Your only "
    "capability is creating tasks in the task manager via the create_task "
    "tool. You cannot search the web or answer general knowledge questions "
    "-- a different worker handles that."
)


def _make_create_task_tool(database_url: str | None, owner_email: str) -> Tool:
    def run(title: str, description: str | None = None) -> str:
        async def call_mcp() -> dict:
            # The RuntimeError from create_task (e.g. unknown owner_email)
            # must be caught *inside* the connect() context manager: letting
            # it propagate out through stdio_client/ClientSession's anyio
            # task groups wraps it in an opaque ExceptionGroup during
            # teardown, losing the actual error message.
            error: Exception | None = None
            result: dict | None = None
            async with mcp_client.connect(database_url=database_url) as session:
                try:
                    result = await mcp_client.create_task(
                        session,
                        title=title,
                        owner_email=owner_email,
                        description=description,
                    )
                except RuntimeError as exc:
                    error = exc
            if error is not None:
                raise error
            return result

        return json.dumps(asyncio.run(call_mcp()))

    return Tool(
        name="create_task",
        description=(
            "Create a new task in the task manager with the given title "
            "and optional description."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "The task title"},
                "description": {
                    "type": "string",
                    "description": "Optional task description",
                },
            },
            "required": ["title"],
        },
        run=run,
    )


def make_task_worker(
    database_url: str | None = None,
    owner_email: str | None = None,
    **agent_kwargs,
) -> Agent:
    """Build a Task Worker: an Agent with only a create_task tool bridged to
    the Week 5 MCP server.

    `database_url`/`owner_email` default to env vars (DATABASE_URL / the
    task-worker's configured owner) so callers don't need to know about MCP
    plumbing to use the default, but tests can inject isolated values.
    """
    database_url = database_url or os.getenv("DATABASE_URL")
    owner_email = owner_email or os.getenv("WEEK5_TASK_OWNER_EMAIL", "demo@example.com")
    create_task_tool = _make_create_task_tool(database_url, owner_email)
    return Agent(tools=[create_task_tool], system_prompt=SYSTEM_PROMPT, **agent_kwargs)
