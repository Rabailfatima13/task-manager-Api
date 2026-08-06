"""A minimal programmatic MCP client for the task-manager MCP server.

Complements the Claude Code connection configured in `.mcp.json` (interactive
use): this module drives the same server through the real MCP protocol over
stdio, so it can be used from automated tests and the demo script without
needing a live Claude Code session.
"""

import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

REPO_ROOT = Path(__file__).resolve().parents[2]


@asynccontextmanager
async def connect(database_url: str | None = None) -> AsyncIterator[ClientSession]:
    """Spawn the task-manager MCP server as a subprocess (stdio transport)
    and yield an initialized ClientSession connected to it.

    `database_url` overrides the server's DATABASE_URL env var so callers
    (tests, the demo script) can point it at an isolated SQLite file instead
    of the app's real tasks.db.
    """
    server_params = StdioServerParameters(
        command="python",
        args=["-m", "week5_orchestration.mcp_server.server"],
        cwd=str(REPO_ROOT),
        env={"DATABASE_URL": database_url} if database_url else None,
    )
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            yield session


async def list_task_resource_uris(session: ClientSession) -> list[str]:
    result = await session.list_resources()
    return [str(r.uri) for r in result.resources]


async def list_tool_names(session: ClientSession) -> list[str]:
    result = await session.list_tools()
    return [t.name for t in result.tools]


async def read_all_tasks(session: ClientSession) -> list[dict]:
    result = await session.read_resource("tasks://all")
    return json.loads(result.contents[0].text)


async def create_task(
    session: ClientSession,
    title: str,
    owner_email: str,
    description: str | None = None,
) -> dict:
    arguments = {"title": title, "owner_email": owner_email}
    if description is not None:
        arguments["description"] = description

    result = await session.call_tool("create_task", arguments)
    if result.is_error:
        message = result.content[0].text if result.content else "unknown error"
        raise RuntimeError(f"create_task failed: {message}")
    return json.loads(result.content[0].text)
