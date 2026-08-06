"""MCP server exposing the task-manager app's task data over MCP.

Exposes exactly one resource and one tool, both built on top of the existing
`app.crud` business logic (Weeks 1-3) rather than reimplementing it:

- Resource `tasks://all`  -> read-only JSON list of every task.
- Tool     `create_task`  -> creates a task for a user, given their email.

Run directly with `python -m week5_orchestration.mcp_server.server` from the
repo root (stdio transport), or register it with an MCP client such as
Claude Code.
"""

import json
import sys
from pathlib import Path

# Allow `from app import crud` etc. to resolve when this file is executed
# directly (not via `python -m` from the repo root, which already has it).
REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from mcp.server import MCPServer  # noqa: E402

from app import crud  # noqa: E402
from app.database import SessionLocal  # noqa: E402
from app.schemas import TaskCreate  # noqa: E402

mcp = MCPServer(
    name="task-manager",
    instructions="Exposes the task-manager app's tasks as an MCP resource and tool.",
)


def _task_to_dict(task) -> dict:
    return {
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "completed": task.completed,
        "owner_id": task.owner_id,
    }


@mcp.resource("tasks://all", mime_type="application/json")
def tasks_all() -> str:
    """Every task currently stored by the task-manager app, across all users."""
    db = SessionLocal()
    try:
        tasks = crud.get_all_tasks(db)
        return json.dumps([_task_to_dict(t) for t in tasks])
    finally:
        db.close()


@mcp.tool()
def create_task(title: str, owner_email: str, description: str | None = None) -> dict:
    """Create a new task for the user with the given email address.

    Reuses app.crud.create_task (the same function the /tasks API route
    calls) so task creation logic isn't duplicated.
    """
    db = SessionLocal()
    try:
        owner = crud.get_user_by_email(db, owner_email)
        if owner is None:
            raise ValueError(f"No user found with email '{owner_email}'")
        task = crud.create_task(
            db, TaskCreate(title=title, description=description), owner_id=owner.id
        )
        return _task_to_dict(task)
    finally:
        db.close()


if __name__ == "__main__":
    mcp.run()
