import os

import requests
from ddgs import DDGS

from . import Tool, register

SEARCH_PROVIDER = os.getenv("SEARCH_PROVIDER", "duckduckgo").lower()
BRAVE_API_KEY = os.getenv("BRAVE_API_KEY")


def _search_duckduckgo(query: str, max_results: int) -> list[dict]:
    results = DDGS().text(query, max_results=max_results)
    return [
        {
            "title": r.get("title", ""),
            "snippet": r.get("body", ""),
            "url": r.get("href", ""),
        }
        for r in results
    ]


def _search_brave(query: str, max_results: int) -> list[dict]:
    if not BRAVE_API_KEY:
        raise RuntimeError(
            "SEARCH_PROVIDER=brave requires BRAVE_API_KEY to be set in .env "
            "(free tier: https://brave.com/search/api/)."
        )
    response = requests.get(
        "https://api.search.brave.com/res/v1/web/search",
        headers={"Accept": "application/json", "X-Subscription-Token": BRAVE_API_KEY},
        params={"q": query, "count": max_results},
        timeout=10,
    )
    response.raise_for_status()
    data = response.json()
    web_results = data.get("web", {}).get("results", [])[:max_results]
    return [
        {
            "title": r.get("title", ""),
            "snippet": r.get("description", ""),
            "url": r.get("url", ""),
        }
        for r in web_results
    ]


def web_search(query: str, max_results: int = 5) -> str:
    """Run a web search and return a plain-text summary of the top results."""
    if SEARCH_PROVIDER == "brave":
        results = _search_brave(query, max_results)
    else:
        results = _search_duckduckgo(query, max_results)

    if not results:
        return "No results found."
    return "\n".join(f"- {r['title']}: {r['snippet']} ({r['url']})" for r in results)


register(
    Tool(
        name="web_search",
        description=(
            "Search the web for current or factual information not already "
            "known. Use this for anything that may be recent, specific, or "
            "outside training data."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "The search query"},
            },
            "required": ["query"],
        },
        run=web_search,
    )
)
