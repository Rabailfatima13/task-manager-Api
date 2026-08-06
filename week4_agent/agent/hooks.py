import datetime
from pathlib import Path
from typing import Any

DEFAULT_LOG_PATH = Path(__file__).resolve().parent.parent / "logs" / "tool_calls.log"


class HookManager:
    """Pre/post-action interceptors around every tool call.

    Runs before() prior to executing a tool and after() once the result is
    known, logging both to console and to a timestamped log file.
    """

    def __init__(self, log_path: Path | None = None) -> None:
        self.log_path = log_path or DEFAULT_LOG_PATH
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def _log(self, line: str) -> None:
        print(line)
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(line + "\n")

    def before(self, tool_name: str, tool_input: dict) -> None:
        timestamp = datetime.datetime.now().isoformat(timespec="seconds")
        self._log(f"[{timestamp}] CALL   {tool_name} input={tool_input}")

    def after(
        self, tool_name: str, tool_input: dict, output: Any, success: bool = True
    ) -> None:
        timestamp = datetime.datetime.now().isoformat(timespec="seconds")
        preview = str(output).replace("\n", " ")[:200]
        self._log(f"[{timestamp}] RESULT {tool_name} output={preview!r}")
