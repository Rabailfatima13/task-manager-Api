# Week 4 – Research Agent

A small, hand-rolled agent built on native tool/function-calling. It can
search the web, read local `.txt`/`.pdf` files, remember facts across a
session, and chain multiple tool calls together to answer multi-hop
questions — with every tool call logged through a pre/post-action hook.

The LLM backend is swappable: **Groq** (free tier, OpenAI-compatible) by
default, or **Anthropic Claude** if you set `LLM_PROVIDER=anthropic`. Either
way the agent loop in `core.py` is identical — `agent/llm.py` normalizes both
providers' responses into the same shape.

This module is independent of the Week 1-3 FastAPI task manager in `app/`
— separate dependencies, separate `.env`, no shared code.

## Architecture

```
week4_agent/
├── agent/
│   ├── llm.py        # Groq/Anthropic client + provider-agnostic create_completion()
│   ├── memory.py      # SessionMemory: turn history + key-value facts
│   ├── hooks.py        # HookManager: pre/post tool-call logging
│   ├── core.py          # Agent: the planner/executor (ReAct) loop
│   └── tools/
│       ├── __init__.py    # Tool dataclass + registry (register/get_tool/all_tools)
│       ├── web_search.py  # web_search tool (DuckDuckGo, swappable to Brave)
│       └── file_reader.py # read_file tool (.txt / .pdf)
├── sample_data/
│   └── project_notes.txt  # sample file used by the demo
├── logs/                  # tool_calls.log written here at runtime (gitignored)
├── tests/                 # pytest, LLM calls mocked — no API cost to run
├── main.py                # demo script
├── requirements.txt
└── .env.example
```

**The loop** (`agent/core.py:Agent.run`): send the conversation + tool specs
to the LLM → if it asks for a tool, execute it and feed the result back →
repeat → stop once the model returns a plain-text answer instead of a tool
call. This is a ReAct-style think → act → observe cycle, driven by native
function calling rather than hand-parsed "Thought:/Action:" text.

**Provider-agnostic by design**: `agent/llm.py:create_completion()` is the
only place that knows whether it's talking to Groq (OpenAI-compatible chat
completions) or Anthropic (Messages API) — it translates the internal message
history to whichever wire format the active provider needs, and translates
the reply back into one normalized shape: `{"content": [...], "stop_reason":
"tool_use" | "end_turn"}`. `core.py` only ever sees that normalized shape, so
switching `LLM_PROVIDER` in `.env` never requires touching the agent loop.

**Tools are plugins**: every skill (`web_search`, `read_file`, and the
built-in `remember_fact`) is a `Tool` (name, description, JSON-schema input,
a `run` callable) registered once at import time. Adding a new plugin means
adding one new file under `agent/tools/` that calls `register(...)` — nothing
else changes. The `input_schema` is plain JSON-schema, which is why `llm.py`
can hand the same tool definitions to either provider's function-calling API
with just a wrapper shape change (not a schema change).

**Memory**: `SessionMemory` keeps the full turn-by-turn conversation (so
Claude sees prior turns automatically — in-context memory) plus an explicit
key-value `facts` dict that the agent writes to itself via the
`remember_fact` tool, and which is injected into the system prompt every
turn. That's what lets it recall a fact from turn 1 in turn 5 even if the
conversation gets long.

**Hooks**: `HookManager.before()`/`after()` wrap every tool execution,
printing to the console and appending a timestamped line to
`logs/tool_calls.log`.

## Setup

```bash
pip install -r week4_agent/requirements.txt
cp week4_agent/.env.example week4_agent/.env
```

Edit `week4_agent/.env` and set `GROQ_API_KEY` (free key, no card needed:
https://console.groq.com/keys). Everything else has a working default — web
search uses free DuckDuckGo out of the box.

To use Claude instead of Groq, set in `.env`:
```
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=your-anthropic-key
```

To switch the search backend to Brave (free tier, 2,000 queries/month) instead
of the DuckDuckGo default, set in `.env`:
```
SEARCH_PROVIDER=brave
BRAVE_API_KEY=your-brave-key
```

## Run the demo

```bash
cd week4_agent
python main.py
```

The demo: tells the agent a fact ("my favorite language is Rust"), then asks
a multi-hop question that requires recalling that fact, searching the web for
the current stable version, and reading `sample_data/project_notes.txt` — all
in one `agent.run()` call. Tool calls print live and land in
`logs/tool_calls.log`.

## Run the tests

From the repo root (uses the root `pyproject.toml` pytest config, which
already includes `week4_agent/tests`):

```bash
pytest
```

Or just this module's tests:

```bash
pytest week4_agent/tests
```

All tests inject a fake `complete_fn` (see `tests/test_core.py`) instead of
calling a real LLM, and mock any network calls — running them costs nothing
and needs no API key.

## Extending

- **New tool/plugin**: add `agent/tools/my_tool.py`, define a `run` function
  and an `input_schema`, call `register(Tool(...))` at module level, then
  import it in `agent/core.py` alongside the existing tool imports.
- **New search provider**: add a `_search_<name>` function in
  `web_search.py` and a branch in `web_search()`, matching the existing
  `_search_brave` pattern.
- **Long-term/vector memory**: `SessionMemory` is the single seam an
  embeddings-backed store (e.g. ChromaDB) would plug into, without touching
  `core.py`.
