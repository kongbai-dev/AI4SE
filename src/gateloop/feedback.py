from __future__ import annotations

import ast
from pathlib import Path

from .models import Action, FeedbackSignal, ToolResult


class FeedbackEngine:
    """Produces objective signals from tool results and generated artifacts."""

    def __init__(self, workspace_root: Path):
        self.root = workspace_root.resolve()

    def evaluate(self, action: Action, result: ToolResult) -> FeedbackSignal:
        if not result.ok:
            category = "command_failed" if action.tool == "run_command" else "tool_failed"
            return FeedbackSignal(False, category, result.output or "Tool execution failed", True)

        if action.tool == "write_file" and str(action.arguments.get("path", "")).endswith(".py"):
            path = (self.root / str(action.arguments["path"])).resolve()
            try:
                ast.parse(path.read_text(encoding="utf-8"))
            except SyntaxError as exc:
                return FeedbackSignal(
                    False, "syntax_error", f"Python syntax error at line {exc.lineno}: {exc.msg}", True
                )
            return FeedbackSignal(True, "syntax_valid", "Python syntax validation passed", False)

        return FeedbackSignal(True, "tool_succeeded", "Tool execution passed its deterministic checks", False)
