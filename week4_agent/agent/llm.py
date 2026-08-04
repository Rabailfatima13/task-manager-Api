import json
import os

from anthropic import Anthropic
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "groq").lower()

_DEFAULT_MODELS = {
    "anthropic": "claude-sonnet-5",
    "groq": "llama-3.3-70b-versatile",
}
DEFAULT_MODEL = os.getenv("LLM_MODEL") or _DEFAULT_MODELS.get(LLM_PROVIDER, "")

_client: Anthropic | OpenAI | None = None


def get_client() -> Anthropic | OpenAI:
    global _client
    if _client is not None:
        return _client

    if LLM_PROVIDER == "anthropic":
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError(
                "LLM_PROVIDER=anthropic requires ANTHROPIC_API_KEY in "
                "week4_agent/.env."
            )
        _client = Anthropic(api_key=api_key)
    elif LLM_PROVIDER == "groq":
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise RuntimeError(
                "LLM_PROVIDER=groq requires GROQ_API_KEY in week4_agent/.env "
                "(free key: https://console.groq.com/keys)."
            )
        _client = OpenAI(api_key=api_key, base_url="https://api.groq.com/openai/v1")
    else:
        raise RuntimeError(
            f"Unknown LLM_PROVIDER '{LLM_PROVIDER}' (use 'groq' or 'anthropic')."
        )

    return _client


def _anthropic_tool_specs(tools) -> list[dict]:
    return [
        {"name": t.name, "description": t.description, "input_schema": t.input_schema}
        for t in tools
    ]


def _openai_tool_specs(tools) -> list[dict]:
    return [
        {
            "type": "function",
            "function": {
                "name": t.name,
                "description": t.description,
                "parameters": t.input_schema,
            },
        }
        for t in tools
    ]


def _to_anthropic_messages(messages: list[dict]) -> list[dict]:
    converted = []
    for m in messages:
        if m["role"] == "tool_results":
            converted.append(
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "tool_result",
                            "tool_use_id": r["tool_use_id"],
                            "content": r["content"],
                        }
                        for r in m["results"]
                    ],
                }
            )
        else:
            converted.append({"role": m["role"], "content": m["content"]})
    return converted


def _to_openai_messages(messages: list[dict]) -> list[dict]:
    converted = []
    for m in messages:
        role = m["role"]
        if role == "tool_results":
            for r in m["results"]:
                converted.append(
                    {
                        "role": "tool",
                        "tool_call_id": r["tool_use_id"],
                        "content": r["content"],
                    }
                )
        elif role == "assistant" and isinstance(m["content"], list):
            text = "".join(b["text"] for b in m["content"] if b["type"] == "text")
            tool_calls = [
                {
                    "id": b["id"],
                    "type": "function",
                    "function": {
                        "name": b["name"],
                        "arguments": json.dumps(b["input"]),
                    },
                }
                for b in m["content"]
                if b["type"] == "tool_use"
            ]
            entry: dict = {"role": "assistant", "content": text or None}
            if tool_calls:
                entry["tool_calls"] = tool_calls
            converted.append(entry)
        else:
            converted.append({"role": role, "content": m["content"]})
    return converted


def create_completion(
    messages: list[dict], system: str, tools: list, model: str | None = None
) -> dict:
    """Send one turn to whichever provider LLM_PROVIDER selects, and return a
    provider-agnostic result: {"content": [block, ...], "stop_reason": ...}.
    stop_reason is "tool_use" or "end_turn".

    Each block is either {"type": "text", "text": ...} or
    {"type": "tool_use", "id": ..., "name": ..., "input": {...}}.
    """
    client = get_client()
    model = model or DEFAULT_MODEL

    if LLM_PROVIDER == "anthropic":
        response = client.messages.create(
            model=model,
            max_tokens=1024,
            system=system,
            tools=_anthropic_tool_specs(tools),
            messages=_to_anthropic_messages(messages),
        )
        content = [
            {"type": "text", "text": b.text}
            if b.type == "text"
            else {"type": "tool_use", "id": b.id, "name": b.name, "input": b.input}
            for b in response.content
        ]
        return {"content": content, "stop_reason": response.stop_reason}

    openai_messages = [
        {"role": "system", "content": system},
        *_to_openai_messages(messages),
    ]
    response = client.chat.completions.create(
        model=model,
        max_tokens=1024,
        messages=openai_messages,
        tools=_openai_tool_specs(tools),
    )
    message = response.choices[0].message
    content = []
    if message.content:
        content.append({"type": "text", "text": message.content})
    for call in message.tool_calls or []:
        content.append(
            {
                "type": "tool_use",
                "id": call.id,
                "name": call.function.name,
                "input": json.loads(call.function.arguments or "{}"),
            }
        )
    stop_reason = "tool_use" if message.tool_calls else "end_turn"
    return {"content": content, "stop_reason": stop_reason}
