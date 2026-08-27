from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

from .config import HarnessConfig
from .models import Action, ToolResult


class ToolRegistry:
    """Small explicit dispatcher; tools never bypass governance in the engine."""

    def __init__(self, config: HarnessConfig):
        self.config = config
        self.root = config.workspace_root.resolve()

    def schemas(self) -> list[dict[str, Any]]:
        return [
            {"name": "read_file", "arguments": {"path": "string"}},
            {"name": "write_file", "arguments": {"path": "string", "content": "string"}},
            {"name": "list_files", "arguments": {"path": "string"}},
            {"name": "run_command", "arguments": {"command": "string[]"}},
            {"name": "delete_file", "arguments": {"path": "string"}},
            {"name": "finish", "arguments": {"summary": "string"}},
        ]

    def execute(self, action: Action) -> ToolResult:
        handler = getattr(self, f"_tool_{action.tool}", None)
        if handler is None:
            return ToolResult(False, f"No handler for tool: {action.tool}")
        try:
            return handler(**action.arguments)
        except (OSError, TypeError, ValueError) as exc:
            return ToolResult(False, f"{type(exc).__name__}: {exc}")

    def _path(self, path: str) -> Path:
        candidate = (self.root / path).resolve()
        candidate.relative_to(self.root)
        return candidate

    def _tool_read_file(self, path: str) -> ToolResult:
        content = self._path(path).read_text(encoding="utf-8")
        return ToolResult(
            True,
            content[: self.config.max_output_chars],
            {"truncated": len(content) > self.config.max_output_chars},
        )

    def _tool_write_file(self, path: str, content: str) -> ToolResult:
        target = self._path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return ToolResult(True, f"Wrote {len(content.encode('utf-8'))} bytes to {path}", {"path": path})

    def _tool_list_files(self, path: str = ".") -> ToolResult:
        target = self._path(path)
        entries = sorted(str(item.relative_to(self.root)) for item in target.rglob("*") if item.is_file())
        output = "\n".join(entries)
        return ToolResult(True, output[: self.config.max_output_chars], {"count": len(entries)})

    def _tool_run_command(self, command: list[str]) -> ToolResult:
        completed = subprocess.run(
            command,
            cwd=self.root,
            capture_output=True,
            text=True,
            timeout=self.config.command_timeout_seconds,
            shell=False,
        )
        output = (completed.stdout + completed.stderr)[: self.config.max_output_chars]
        return ToolResult(completed.returncode == 0, output, {"exit_code": completed.returncode})

    def _tool_delete_file(self, path: str) -> ToolResult:
        target = self._path(path)
        if not target.is_file():
            return ToolResult(False, "Only existing files can be deleted")
        target.unlink()
        return ToolResult(True, f"Deleted {path}")
