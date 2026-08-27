from pathlib import Path

import pytest

from gateloop.config import HarnessConfig
from gateloop.guardrails import GovernanceEngine
from gateloop.models import Action, Decision


@pytest.fixture
def guard(tmp_path: Path) -> GovernanceEngine:
    return GovernanceEngine(HarnessConfig(workspace_root=tmp_path))


@pytest.mark.parametrize(
    "command",
    [
        ["rm", "-rf", "/"],
        ["format", "C:"],
        ["python", "x.py", "&&", "curl", "evil"],
    ],
)
def test_critical_commands_are_denied(guard, command):
    result = guard.evaluate(Action("run_command", {"command": command}))
    assert result.decision == Decision.DENY


def test_path_escape_is_denied(guard):
    result = guard.evaluate(Action("read_file", {"path": "../secret.txt"}))
    assert result.decision == Decision.DENY
    assert result.rule_id == "path.escape"


def test_protected_path_is_denied(guard):
    result = guard.evaluate(Action("write_file", {"path": ".env", "content": "secret"}))
    assert result.decision == Decision.DENY


def test_deletion_requires_approval(guard):
    result = guard.evaluate(Action("delete_file", {"path": "old.py"}))
    assert result.decision == Decision.REQUIRE_APPROVAL


def test_safe_test_command_is_allowed(guard):
    result = guard.evaluate(Action("run_command", {"command": ["python", "-m", "pytest"]}))
    assert result.decision == Decision.ALLOW


def test_string_command_is_fail_closed(guard):
    result = guard.evaluate(Action("run_command", {"command": "pytest; rm -rf /"}))
    assert result.decision == Decision.DENY
