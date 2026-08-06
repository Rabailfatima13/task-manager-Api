# Week 5 — MCP, Multi-Agent Orchestration & Tool Design

Builds on `week4_agent/` (Week 4's ReAct research agent) and the Week 1-3
FastAPI task-manager app (`app/`). Implemented incrementally, one Week 5
requirement at a time.

## Current status

- [x] MCP server exposing one resource and one tool (`mcp_server/`)
- [x] MCP client connection (Claude Code + a programmatic client)
- [x] Supervisor + worker multi-agent orchestration (`agents/`)
- [ ] Tracing across the agent graph
- [ ] Phase 3 project proposal

## Multi-agent orchestration (`agents/`)

- **`supervisor.py`** — `Supervisor.handle(request)` routes a request to
  exactly one worker (`choose_worker`, a small keyword heuristic for now)
  and returns `{"worker": name, "result": text}`. Holds no tools itself.
- **`research_worker.py`** — `make_research_worker()`: an `Agent` with only
  the Week 4 `web_search` tool.
- **`task_worker.py`** — `make_task_worker(database_url=None, owner_email=None)`:
  an `Agent` with only a `create_task` tool bridged to the Week 5 MCP server
  via `mcp_client`.

Run the demo (real LLM + real web search + real MCP tool call, against an
isolated throwaway database):

```bash
python -m week5_orchestration.demo_multi_agent
```

## MCP server (`mcp_server/server.py`)

Exposes the existing task-manager app's data over MCP, reusing `app.crud`
directly rather than duplicating business logic:

- **Resource `tasks://all`** — read-only JSON list of every task
  (`{id, title, description, completed, owner_id}` per task).
- **Tool `create_task(title, owner_email, description=None)`** — creates a
  task for the user with the given email, via `app.crud.create_task` (the
  same function the `/tasks` API route uses). Raises a clear `ValueError`
  if no user with that email exists.

### Run it

From the repo root:

```bash
python -m week5_orchestration.mcp_server.server
```

This starts the server on stdio, ready for an MCP client (e.g. Claude Code)
to connect to.

### Install

```bash
pip install -r week5_orchestration/requirements.txt
```

(`week4_agent`'s and the root app's dependencies are reused as-is — no
duplicate `anthropic`/`fastapi`/etc. entries here.)

## Connecting a client

### Claude Code (interactive)

The server is registered at **project scope** in `.mcp.json` (repo root, safe
to commit — no secrets, just a command to run):

```json
{
  "mcpServers": {
    "task-manager": {
      "type": "stdio",
      "command": "python",
      "args": ["-m", "week5_orchestration.mcp_server.server"],
      "env": {}
    }
  }
}
```

This was created with:

```bash
claude mcp add task-manager -s project -- python -m week5_orchestration.mcp_server.server
```

On the next `claude` session in this repo, approve it once (`claude mcp list`
shows it as "Pending approval" until then), and Claude Code can list/read
`tasks://all` and call `create_task` directly from the chat.

### Programmatic client (`mcp_client/client.py`)

Used by the tests and `demo_mcp_client.py` to drive the server through the
real MCP protocol (not in-process function calls) without needing a live
Claude Code session. Spawns the server as a subprocess over stdio via the
official `mcp` SDK's `stdio_client` + `ClientSession`, and optionally points
it at an isolated `DATABASE_URL` so demos/tests never touch the app's real
`tasks.db`.

Run the demo:

```bash
python -m week5_orchestration.demo_mcp_client
```
