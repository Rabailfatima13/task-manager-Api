"""Multi-agent orchestration: a Supervisor that routes a user request to one
of two narrowly-scoped worker agents (ResearchWorker, TaskWorker), each built
on Week 4's `Agent` class.

Importing this package puts `week4_agent/` on sys.path so submodules can
`from agent.core import Agent` the same way week4_agent's own tests do
(pytest gets this via pyproject.toml's `pythonpath`; standalone scripts need
it done explicitly -- the same thing mcp_server/server.py does for `app`).
"""

import sys
from pathlib import Path

_WEEK4_AGENT_DIR = Path(__file__).resolve().parents[2] / "week4_agent"
if str(_WEEK4_AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(_WEEK4_AGENT_DIR))
