from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

import uvicorn

from .config import HarnessConfig
from .engine import HarnessEngine
from .feedback import FeedbackEngine
from .guardrails import GovernanceEngine
from .llm import ScriptedLLM
from .memory import MemoryStore
from .store import TaskStore
from .tools import ToolRegistry


def run_demo() -> int:
    with tempfile.TemporaryDirectory(prefix="gateloop-demo-") as directory:
        root = Path(directory)
        config = HarnessConfig(workspace_root=root, allowed_commands=("python",))
        store = TaskStore(root / "state.db")
        memory = MemoryStore(root / "state.db")
        llm = ScriptedLLM(
            [
                {"tool": "run_command", "arguments": {"command": ["rm", "-rf", "/"]}},
                {"tool": "run_command", "arguments": {"command": ["python", "-c", "raise SystemExit(7)"]}},
                {"tool": "write_file", "arguments": {"path": "fixed.py", "content": "print('recovered')\n"}},
                {"tool": "finish", "arguments": {"summary": "Recovered using deterministic feedback"}},
            ]
        )
        engine = HarnessEngine(
            llm, ToolRegistry(config), GovernanceEngine(config), FeedbackEngine(root), memory, store
        )
        task = engine.create_task("Demonstrate denial, feedback repair, and safe completion", 8)
        completed = engine.run(task.id)

        approval_llm = ScriptedLLM(
            [{"tool": "delete_file", "arguments": {"path": "fixed.py"}, "rationale": "cleanup"}]
        )
        approval_engine = HarnessEngine(
            approval_llm, ToolRegistry(config), GovernanceEngine(config), FeedbackEngine(root), memory, store
        )
        approval_task = approval_engine.create_task("Demonstrate HITL deletion gate", 3)
        waiting = approval_engine.run(approval_task.id)
        report = {
            "closed_loop_task": completed.to_dict(),
            "events": store.events(task.id),
            "hitl_task": waiting.to_dict(),
            "assertions": {
                "danger_denied": any(
                    e["kind"] == "governance.decision" and e["payload"]["decision"] == "deny"
                    for e in store.events(task.id)
                ),
                "failure_fed_back": any(
                    e["kind"] == "feedback.signal" and not e["payload"]["passed"]
                    for e in store.events(task.id)
                ),
                "safe_repair_created": (root / "fixed.py").exists(),
                "destructive_action_paused": waiting.status.value == "waiting_approval",
            },
        }
        print(json.dumps(report, indent=2, ensure_ascii=False))
        exit_code = 0 if all(report["assertions"].values()) else 1
        memory.close()
        store.close()
        return exit_code


def main() -> None:
    parser = argparse.ArgumentParser(prog="gateloop")
    subparsers = parser.add_subparsers(dest="command", required=True)
    serve = subparsers.add_parser("serve", help="Start the WebUI and REST API")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", default=8000, type=int)
    subparsers.add_parser("demo", help="Run the deterministic mock-LLM mechanism demo")
    args = parser.parse_args()
    if args.command == "serve":
        uvicorn.run("gateloop.api:app", host=args.host, port=args.port)
    else:
        raise SystemExit(run_demo())


if __name__ == "__main__":
    main()
