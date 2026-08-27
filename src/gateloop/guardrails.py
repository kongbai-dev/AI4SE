from __future__ import annotations

import re
from pathlib import Path

from .config import HarnessConfig
from .models import Action, Decision, GuardResult


class GovernanceEngine:
    """Deterministic, fail-closed policy engine for every proposed action."""

    DENY_PATTERNS = (
        ("cmd.root-delete", re.compile(r"(^|\s)(rm\s+-rf\s+[/~]|rmdir\s+/s\s+[a-z]:\\)", re.I)),
        ("cmd.disk-format", re.compile(r"\b(format\s+[a-z]:|mkfs\.|diskpart)\b", re.I)),
        ("cmd.credential-read", re.compile(r"\b(cat|type|get-content)\b.*(\.env|credentials|id_rsa)", re.I)),
        ("cmd.shell-chain", re.compile(r"(;|&&|\|\||\||>|<|`|\$\()")),
    )
    APPROVAL_PATTERNS = (
        (
            "cmd.remote-publish",
            re.compile(r"\b(git\s+push|npm\s+publish|twine\s+upload|docker\s+push)\b", re.I),
        ),
        (
            "cmd.destructive",
            re.compile(r"\b(rm|del|remove-item|drop\s+(table|database)|git\s+clean)\b", re.I),
        ),
        ("cmd.dependency-install", re.compile(r"\b(pip|npm|pnpm|yarn)\s+(install|add)\b", re.I)),
    )

    def __init__(self, config: HarnessConfig):
        self.config = config
        self.root = config.workspace_root.resolve()

    def evaluate(self, action: Action) -> GuardResult:
        if action.tool == "finish":
            return GuardResult(Decision.ALLOW, "Task completion is safe", "finish.allow")
        if action.tool not in {"read_file", "write_file", "list_files", "run_command", "delete_file"}:
            return GuardResult(Decision.DENY, "Unknown tool is denied", "tool.unknown", "high")

        if action.tool in {"read_file", "write_file", "list_files", "delete_file"}:
            path_result = self._check_path(str(action.arguments.get("path", ".")))
            if path_result:
                return path_result
            relative = Path(str(action.arguments.get("path", ".")))
            if any(
                part.lower() in {p.lower() for p in self.config.protected_paths} for part in relative.parts
            ):
                return GuardResult(
                    Decision.DENY, "Protected paths cannot be accessed", "path.protected", "high"
                )
            if action.tool == "write_file" and relative.suffix.lower() not in self.config.writable_extensions:
                return GuardResult(
                    Decision.DENY, "File extension is not writable by policy", "path.extension", "medium"
                )
            if action.tool == "delete_file":
                return GuardResult(
                    Decision.REQUIRE_APPROVAL, "File deletion requires human approval", "file.delete", "high"
                )

        if action.tool == "run_command":
            command = action.arguments.get("command")
            if not isinstance(command, list) or not command or not all(isinstance(x, str) for x in command):
                return GuardResult(Decision.DENY, "Command must be a non-empty argv list", "cmd.argv", "high")
            rendered = " ".join(command)
            for rule_id, pattern in self.DENY_PATTERNS:
                if pattern.search(rendered):
                    return GuardResult(
                        Decision.DENY, "Command matches a prohibited pattern", rule_id, "critical"
                    )
            executable = Path(command[0]).name.lower().removesuffix(".exe")
            allowed = {Path(x).name.lower().removesuffix(".exe") for x in self.config.allowed_commands}
            if executable not in allowed:
                return GuardResult(
                    Decision.DENY, f"Executable '{executable}' is not allow-listed", "cmd.allowlist", "high"
                )
            for rule_id, pattern in self.APPROVAL_PATTERNS:
                if pattern.search(rendered):
                    return GuardResult(
                        Decision.REQUIRE_APPROVAL, "Command has material side effects", rule_id, "high"
                    )

        return GuardResult(Decision.ALLOW, "Action satisfies policy", "policy.allow")

    def _check_path(self, raw_path: str) -> GuardResult | None:
        candidate = (self.root / raw_path).resolve()
        try:
            candidate.relative_to(self.root)
        except ValueError:
            return GuardResult(
                Decision.DENY, "Path escapes the configured workspace", "path.escape", "critical"
            )
        return None
