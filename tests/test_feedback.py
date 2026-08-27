from pathlib import Path

from gateloop.feedback import FeedbackEngine
from gateloop.models import Action, ToolResult


def test_failed_command_becomes_retryable_signal(tmp_path: Path):
    signal = FeedbackEngine(tmp_path).evaluate(
        Action("run_command", {"command": ["pytest"]}), ToolResult(False, "1 failed", {"exit_code": 1})
    )
    assert not signal.passed
    assert signal.category == "command_failed"
    assert signal.retryable


def test_invalid_python_is_objectively_rejected(tmp_path: Path):
    (tmp_path / "broken.py").write_text("def nope(:\n", encoding="utf-8")
    signal = FeedbackEngine(tmp_path).evaluate(
        Action("write_file", {"path": "broken.py", "content": "def nope(:\n"}), ToolResult(True, "written")
    )
    assert not signal.passed
    assert signal.category == "syntax_error"


def test_valid_python_passes(tmp_path: Path):
    (tmp_path / "valid.py").write_text("value = 1\n", encoding="utf-8")
    signal = FeedbackEngine(tmp_path).evaluate(
        Action("write_file", {"path": "valid.py", "content": "value = 1\n"}), ToolResult(True, "written")
    )
    assert signal.passed
    assert signal.category == "syntax_valid"
