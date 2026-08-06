"""Research Worker: a narrowly-scoped Agent whose only capability is web
search. Reuses Week 4's `web_search` Tool unchanged -- no new search logic.
"""

from agent.core import Agent
from agent.tools import get_tool

SYSTEM_PROMPT = (
    "You are the Research Worker, a narrowly-scoped sub-agent. Your only "
    "capability is web search. Use the web_search tool to find current or "
    "factual information, then give a concise answer based on what you "
    "find. You cannot create, read, or manage tasks -- a different worker "
    "handles that."
)


def make_research_worker(**agent_kwargs) -> Agent:
    """Build a Research Worker: an Agent with only the web_search tool."""
    web_search_tool = get_tool("web_search")
    if web_search_tool is None:
        raise RuntimeError(
            "web_search tool is not registered -- import agent.core (or "
            "agent.tools.web_search) before calling make_research_worker()."
        )
    return Agent(tools=[web_search_tool], system_prompt=SYSTEM_PROMPT, **agent_kwargs)
