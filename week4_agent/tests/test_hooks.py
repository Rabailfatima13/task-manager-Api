from agent.hooks import HookManager


def test_before_and_after_write_timestamped_log_lines(tmp_path):
    log_path = tmp_path / "tool_calls.log"
    hooks = HookManager(log_path=log_path)

    hooks.before("web_search", {"query": "rust latest version"})
    hooks.after("web_search", {"query": "rust latest version"}, "Rust 1.90 (stable)")

    lines = log_path.read_text(encoding="utf-8").splitlines()

    assert len(lines) == 2
    assert "CALL" in lines[0] and "web_search" in lines[0]
    assert "RESULT" in lines[1] and "Rust 1.90" in lines[1]
    # ISO timestamp like [2026-08-03T12:00:00]
    assert lines[0].startswith("[") and "T" in lines[0].split("]")[0]


def test_after_truncates_long_output(tmp_path):
    log_path = tmp_path / "tool_calls.log"
    hooks = HookManager(log_path=log_path)

    hooks.after("read_file", {"path": "notes.txt"}, "x" * 500)

    line = log_path.read_text(encoding="utf-8").splitlines()[0]
    assert len(line) < 350
