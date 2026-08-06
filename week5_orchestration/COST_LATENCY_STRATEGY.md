# Week 5 — Cost & Latency Strategy

Where this system spends tokens and time, and why — for the Supervisor /
Research Worker / Task Worker architecture built in this repo. This is a
strategy document for an educational project, not a production
observability plan.

## Where LLM calls actually happen

There is exactly **one** call site in the whole system:
`Agent.complete_fn(...)` inside the ReAct loop
([week4_agent/agent/core.py](../week4_agent/agent/core.py), `Agent.run`).
It runs once per loop iteration, up to `max_steps`. Nothing else —
`Supervisor.choose_worker`, the MCP server/client, or the tracing layer —
calls an LLM.

## A. Avoid unnecessary LLM calls

Already true today, not changed by this step:

| Operation | Uses an LLM? | Why |
|---|---|---|
| Supervisor routing (`choose_worker`) | No — keyword heuristic | Two coarse categories don't need a model call; an LLM routing decision would add a full round-trip (~1-2s) and tokens for a decision `"task" in text.lower()` already makes correctly for this scope |
| Tool input validation | No — JSON-Schema on the tool, enforced before/around the call | Validation is structural, not a judgment call |
| Tracing / logging | No — plain Python (`TracingHookManager`, `TraceCollector`) | Bookkeeping, not reasoning |
| `remember_fact` storage | No — `SessionMemory.remember` is a dict write | Only the *decision* to call it costs an LLM step (already budgeted as part of the worker's own reasoning) |

## B. Keep worker prompts narrow

Each worker gets only its own tool(s) + `remember_fact` — not the full
tool registry. `ResearchWorker` never carries `create_task`'s schema;
`TaskWorker` never carries `web_search`'s. This was already built into the
worker factories two steps ago (`Agent(tools=[...], system_prompt=...)`);
it's re-stated here because it's directly a cost decision: every extra
tool schema sent on every step is pure overhead when the worker will never
call it.

## C. Limit multi-agent depth

Current graph is exactly `Supervisor -> Worker -> Tool -> Result` — one
hop, no worker calls another agent, no recursive supervision. Kept this
way deliberately: each extra hop is at least one more LLM round-trip.
Nothing in this step adds depth.

## D. Repeated MCP startup — analyzed, not changed

`TaskWorker`'s `create_task` tool opens a fresh `mcp_client.connect()`
(spawns a new `python -m week5_orchestration.mcp_server.server` subprocess)
on **every single call**. Measured via the new trace timing (see below):
subprocess startup + MCP handshake dominates a `create_task` call's
duration — comparable to or larger than the LLM call that decided to make
it.

**Trade-off, accepted for this project:** a pooled/reused MCP connection
would remove that startup cost but adds real complexity — session
lifecycle management, reconnect-on-failure handling, and shared mutable
state across calls. For a project where a worker makes at most a
handful of `create_task` calls per request, the per-call subprocess is
simple, fully isolated (no state to corrupt between calls), and correct.
**Not changing this** — connection pooling is exactly the kind of
production-grade complexity this step is scoped to avoid. If Task Worker
call volume grew significantly, pooling would be the first thing to
revisit.

## E. Keep expensive calls purposeful

Already the shape of the system: a simple task-creation request only ever
reaches `TaskWorker` (no unnecessary research call); a research request
only ever reaches `ResearchWorker` (no unnecessary task-manager touch).
The Supervisor's one-worker-per-request routing enforces this structurally
— there's no code path where both workers run for a single request.

## What is and isn't measurable right now

**Measurable, and now traced (see below):** wall-clock duration per tool
call (`started_at`/`completed_at`/`duration_ms` on `TraceEvent`), and a
call count (`LLMCallCounter`).

**Not measurable without a further change, so not invented here:** exact
token counts. Both providers' raw API responses *do* include usage data
(`usage.input_tokens`/`output_tokens` for Anthropic, `usage.prompt_tokens`/
`completion_tokens` for Groq's OpenAI-compatible endpoint) — but
`create_completion()` in `week4_agent/agent/llm.py` currently normalizes
the response down to `{"content": [...], "stop_reason": ...}` and discards
`usage` before returning it. Threading that through would be a real (if
small) change to `llm.py`'s return contract, out of scope for this
lightweight step — documented here rather than estimated or faked.
