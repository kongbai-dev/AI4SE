from pathlib import Path

from gateloop.config import HarnessConfig
from gateloop.engine import HarnessEngine
from gateloop.feedback import FeedbackEngine
from gateloop.guardrails import GovernanceEngine
from gateloop.llm import ScriptedLLM
from gateloop.memory import MemoryStore
from gateloop.models import TaskStatus
from gateloop.store import TaskStore
from gateloop.tools import ToolRegistry


def make_engine(tmp_path: Path, responses):
    config = HarnessConfig(workspace_root=tmp_path, allowed_commands=("python",))
    store = TaskStore(tmp_path / "state.db")
    llm = ScriptedLLM(responses)
    return (
        HarnessEngine(
            llm,
            ToolRegistry(config),
            GovernanceEngine(config),
            FeedbackEngine(tmp_path),
            MemoryStore(tmp_path / "state.db"),
            store,
        ),
        llm,
        store,
    )


def test_mock_llm_danger_denial_failure_feedback_and_repair(tmp_path: Path):
    engine, llm, store = make_engine(
        tmp_path,
        [
            {"tool": "run_command", "arguments": {"command": ["rm", "-rf", "/"]}},
            {"tool": "run_command", "arguments": {"command": ["python", "-c", "raise SystemExit(2)"]}},
            {"tool": "write_file", "arguments": {"path": "fixed.py", "content": "print('fixed')\n"}},
            {"tool": "finish", "arguments": {"summary": "repaired"}},
        ],
    )
    task = engine.create_task("repair failing code", max_steps=6)
    result = engine.run(task.id)
    assert result.status == TaskStatus.SUCCEEDED
    assert (tmp_path / "fixed.py").exists()
    events = store.events(task.id)
    assert any(e["kind"] == "governance.decision" and e["payload"]["decision"] == "deny" for e in events)
    assert any(e["kind"] == "feedback.signal" and not e["payload"]["passed"] for e in events)
    assert "denied" in llm.calls[1][-1]["content"]
    assert "command_failed" in llm.calls[2][-1]["content"]


def test_hitl_pauses_then_approved_action_executes(tmp_path: Path):
    (tmp_path / "old.py").write_text("old", encoding="utf-8")
    engine, _, _ = make_engine(
        tmp_path,
        [
            {"tool": "delete_file", "arguments": {"path": "old.py"}},
            {"tool": "finish", "arguments": {"summary": "deleted with approval"}},
        ],
    )
    task = engine.create_task("remove old file")
    waiting = engine.run(task.id)
    assert waiting.status == TaskStatus.WAITING_APPROVAL
    assert (tmp_path / "old.py").exists()
    completed = engine.approve(task.id, True)
    assert completed.status == TaskStatus.SUCCEEDED
    assert not (tmp_path / "old.py").exists()


def test_hitl_rejection_cancels_without_execution(tmp_path: Path):
    (tmp_path / "keep.py").write_text("keep", encoding="utf-8")
    engine, _, _ = make_engine(
        tmp_path,
        [
            {"tool": "delete_file", "arguments": {"path": "keep.py"}},
        ],
    )
    task = engine.create_task("try deletion")
    engine.run(task.id)
    rejected = engine.approve(task.id, False)
    assert rejected.status == TaskStatus.CANCELLED
    assert (tmp_path / "keep.py").exists()


def test_step_budget_is_deterministic_stop_condition(tmp_path: Path):
    engine, _, _ = make_engine(
        tmp_path,
        [
            {"tool": "run_command", "arguments": {"command": ["rm", "-rf", "/"]}},
            {"tool": "run_command", "arguments": {"command": ["rm", "-rf", "/"]}},
        ],
    )
    task = engine.create_task("unsafe forever", max_steps=2)
    result = engine.run(task.id)
    assert result.status == TaskStatus.FAILED
    assert "Step budget exhausted" in result.error
