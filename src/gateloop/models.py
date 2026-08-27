from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import StrEnum
from typing import Any


class TaskStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    WAITING_APPROVAL = "waiting_approval"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Decision(StrEnum):
    ALLOW = "allow"
    REQUIRE_APPROVAL = "require_approval"
    DENY = "deny"


@dataclass(frozen=True)
class Action:
    tool: str
    arguments: dict[str, Any] = field(default_factory=dict)
    rationale: str = ""

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "Action":
        if not isinstance(value, dict) or not isinstance(value.get("tool"), str):
            raise ValueError("LLM action must be an object with a string 'tool'")
        arguments = value.get("arguments", {})
        if not isinstance(arguments, dict):
            raise ValueError("action.arguments must be an object")
        return cls(value["tool"], arguments, str(value.get("rationale", "")))

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class GuardResult:
    decision: Decision
    reason: str
    rule_id: str
    risk: str = "low"


@dataclass(frozen=True)
class ToolResult:
    ok: bool
    output: str
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class FeedbackSignal:
    passed: bool
    category: str
    message: str
    retryable: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Task:
    id: str
    goal: str
    workspace: str
    status: TaskStatus = TaskStatus.PENDING
    step_count: int = 0
    max_steps: int = 12
    pending_action: Action | None = None
    error: str | None = None
    result: str | None = None

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["status"] = self.status.value
        return data
