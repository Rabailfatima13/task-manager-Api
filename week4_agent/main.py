from pathlib import Path

from agent.core import Agent

SAMPLE_FILE = Path(__file__).parent / "sample_data" / "project_notes.txt"


def main() -> None:
    agent = Agent()

    print("=== Turn 1: give the agent a fact to remember ===")
    reply = agent.run("Remember that my favorite programming language is Rust.")
    print(f"\nAgent: {reply}\n")

    print("=== Turn 2: multi-hop question (memory + web search + file read) ===")
    question = (
        "What is the latest stable version of the programming language I told "
        f"you I like, and does {SAMPLE_FILE} raise any concern about it? "
        "Use the tools available to you rather than guessing."
    )
    reply = agent.run(question)
    print(f"\nAgent: {reply}")

    print(
        "\n(See week4_agent/logs/tool_calls.log for the full timestamped tool-call log)"
    )


if __name__ == "__main__":
    main()
