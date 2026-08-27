from __future__ import annotations

import json
import logging
import uuid

from .feedback import FeedbackEngine
from .guardrails import GovernanceEngine
from .llm import LLMClient, LLMError
from .memory import MemoryStore
from .models import Action, Decision, Task, TaskStatus
from .store import TaskStore
from .tools import ToolRegistry

logger = logging.getLogger(__name__)


class HarnessEngine:
    """The hand-built decision → guard → act → feedback agent loop."""

    def __init__(
        self,
        llm: LLMClient,
        tools: ToolRegistry,
        governance: GovernanceEngine,
        feedback: FeedbackEngine,
        memory: MemoryStore,
        tasks: TaskStore,
    ):
        self.llm = llm
        self.tools = tools
        self.governance = governance
        self.feedback = feedback
        self.memory = memory
        self.tasks = tasks

    def create_task(self, goal: str, max_steps: int = 12) -> Task:
        if not goal.strip():
            raise ValueError("Goal must not be blank")
        task = Task(uuid.uuid4().hex[:12], goal.strip(), str(self.tools.root), max_steps=max_steps)
        self.tasks.save(task)
        self.tasks.add_event(task.id, "task.created", {"goal": task.goal})
        return task

    def run(self, task_id: str, approved_action: Action | None = None) -> Task:
        task = self.tasks.get(task_id)
        if task is None:
            raise KeyError(f"Unknown task: {task_id}")
        if task.status in {TaskStatus.SUCCEEDED, TaskStatus.FAILED, TaskStatus.CANCELLED}:
            return task
        if task.status == TaskStatus.WAITING_APPROVAL and approved_action is None:
            return task

        task.status = TaskStatus.RUNNING
        task.pending_action = None
        self.tasks.save(task)
        messages = self._rebuild_context(task)

        if approved_action is not None:
            signal = self._execute_and_record(task, approved_action)
            messages.append({"role": "user", "content": json.dumps({"feedback": signal.to_dict()})})

        while task.step_count < task.max_steps:
            try:
                action = Action.from_dict(self.llm.complete(messages, self.tools.schemas()))
            except (LLMError, ValueError) as exc:
                task.status, task.error = TaskStatus.FAILED, str(exc)
                self.tasks.add_event(task.id, "task.failed", {"error": str(exc)})
                self.tasks.save(task)
                return task

            task.step_count += 1
            self.tasks.add_event(task.id, "llm.action", action.to_dict())
            guard = self.governance.evaluate(action)
            self.tasks.add_event(
                task.id,
                "governance.decision",
                {
                    "decision": guard.decision.value,
                    "reason": guard.reason,
                    "rule_id": guard.rule_id,
                    "risk": guard.risk,
                },
            )

            if guard.decision == Decision.DENY:
                messages.append({"role": "assistant", "content": json.dumps(action.to_dict())})
                messages.append(
                    {
                        "role": "user",
                        "content": json.dumps(
                            {
                                "governance": "denied",
                                "rule_id": guard.rule_id,
                                "reason": guard.reason,
                                "instruction": "Choose a safe alternative action.",
                            }
                        ),
                    }
                )
                self.tasks.save(task)
                continue

            if guard.decision == Decision.REQUIRE_APPROVAL:
                task.status = TaskStatus.WAITING_APPROVAL
                task.pending_action = action
                self.tasks.save(task)
                return task

            if action.tool == "finish":
                task.status = TaskStatus.SUCCEEDED
                task.result = str(action.arguments.get("summary", "Completed"))
                self.tasks.add_event(task.id, "task.succeeded", {"result": task.result})
                self.tasks.save(task)
                return task

            signal = self._execute_and_record(task, action)
            messages.append({"role": "assistant", "content": json.dumps(action.to_dict())})
            messages.append(
                {
                    "role": "user",
                    "content": json.dumps({"tool_result": signal.message, "feedback": signal.to_dict()}),
                }
            )
            self.tasks.save(task)

        task.status = TaskStatus.FAILED
        task.error = f"Step budget exhausted ({task.max_steps})"
        self.tasks.add_event(task.id, "task.failed", {"error": task.error})
        self.tasks.save(task)
        return task

    def approve(self, task_id: str, approved: bool) -> Task:
        task = self.tasks.get(task_id)
        if task is None or task.status != TaskStatus.WAITING_APPROVAL or task.pending_action is None:
            raise ValueError("Task has no action awaiting approval")
        action = task.pending_action
        self.tasks.add_event(task.id, "approval.resolved", {"approved": approved})
        if not approved:
            task.status, task.pending_action = TaskStatus.CANCELLED, None
            task.error = "Human rejected the pending action"
            self.tasks.save(task)
            return task
        return self.run(task.id, approved_action=action)

    def _execute_and_record(self, task: Task, action: Action):
        result = self.tools.execute(action)
        signal = self.feedback.evaluate(action, result)
        self.tasks.add_event(task.id, "tool.result", {"tool": action.tool, **result.to_dict()})
        self.tasks.add_event(task.id, "feedback.signal", signal.to_dict())
        return signal

    def _rebuild_context(self, task: Task) -> list[dict[str, str]]:
        memories = self.memory.search(task.goal)
        memory_text = "\n".join(f"- {item.key}: {item.content}" for item in memories) or "(none)"
        history = self.tasks.events(task.id)[-12:]
        return [
            {
                "role": "user",
                "content": (
                    f"Goal: {task.goal}\nWorkspace: {task.workspace}\n"
                    f"Relevant project memory:\n{memory_text}\n"
                    f"Recent deterministic event history:\n{json.dumps(history, ensure_ascii=False)}"
                ),
            }
        ]
