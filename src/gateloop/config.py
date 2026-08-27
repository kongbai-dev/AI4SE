from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class HarnessConfig:
    workspace_root: Path
    max_steps: int = 12
    command_timeout_seconds: int = 30
    max_output_chars: int = 12_000
    allowed_commands: tuple[str, ...] = ("python", "python3", "pytest", "ruff", "mypy", "git", "npm", "node")
    writable_extensions: tuple[str, ...] = (
        ".py",
        ".js",
        ".ts",
        ".tsx",
        ".jsx",
        ".json",
        ".toml",
        ".yaml",
        ".yml",
        ".md",
        ".txt",
        ".css",
        ".html",
        ".sql",
        ".ini",
        ".cfg",
    )
    protected_paths: tuple[str, ...] = (".git", ".env", ".gateloop")
    extra: dict[str, object] = field(default_factory=dict)

    @classmethod
    def load(cls, path: Path, workspace_override: Path | None = None) -> "HarnessConfig":
        raw = json.loads(path.read_text(encoding="utf-8"))
        workspace = workspace_override or Path(raw.pop("workspace_root", "."))
        for key in ("allowed_commands", "writable_extensions", "protected_paths"):
            if key in raw:
                raw[key] = tuple(raw[key])
        known = {f.name for f in cls.__dataclass_fields__.values()}
        extra = {k: raw.pop(k) for k in list(raw) if k not in known}
        return cls(workspace_root=workspace.resolve(), extra=extra, **raw)
