from agent.memory import SessionMemory


def test_facts_summary_empty_by_default():
    memory = SessionMemory()
    assert memory.facts_summary() == "No facts remembered yet."


def test_remember_and_recall_facts():
    memory = SessionMemory()
    memory.remember("favorite_language", "Rust")
    memory.remember("timezone", "PKT")

    summary = memory.facts_summary()

    assert "favorite_language: Rust" in summary
    assert "timezone: PKT" in summary


def test_history_tracks_turns_in_order():
    memory = SessionMemory()
    memory.add_user_message("hello")
    memory.add_assistant_message("hi there")

    assert memory.history == [
        {"role": "user", "content": "hello"},
        {"role": "assistant", "content": "hi there"},
    ]
