from dataclasses import dataclass, field


@dataclass
class SessionMemory:
    """Session-scoped memory: full turn history (in-context) plus an explicit
    key-value fact store the agent can write to and recall from on demand."""

    history: list[dict] = field(default_factory=list)
    facts: dict[str, str] = field(default_factory=dict)

    def add_user_message(self, content: str) -> None:
        self.history.append({"role": "user", "content": content})

    def add_assistant_message(self, content: str) -> None:
        self.history.append({"role": "assistant", "content": content})

    def remember(self, key: str, value: str) -> None:
        self.facts[key] = value

    def facts_summary(self) -> str:
        if not self.facts:
            return "No facts remembered yet."
        return "\n".join(f"- {key}: {value}" for key, value in self.facts.items())
