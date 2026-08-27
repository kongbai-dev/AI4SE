from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .config import HarnessConfig
from .credentials import LocalCredentialStore
from .engine import HarnessEngine
from .feedback import FeedbackEngine
from .guardrails import GovernanceEngine
from .llm import OpenAICompatibleLLM, ScriptedLLM
from .memory import MemoryStore
from .observability import configure_logging
from .store import TaskStore
from .tools import ToolRegistry


class TaskRequest(BaseModel):
    goal: str = Field(min_length=1, max_length=4000)
    max_steps: int = Field(default=12, ge=1, le=50)


class ApprovalRequest(BaseModel):
    approved: bool


class CredentialRequest(BaseModel):
    secret: str = Field(min_length=1, max_length=1000)


class MemoryRequest(BaseModel):
    key: str = Field(min_length=1, max_length=120)
    content: str = Field(min_length=1, max_length=4000)
    tags: str = Field(default="", max_length=500)


def create_app(state_dir: Path | None = None, workspace: Path | None = None) -> FastAPI:
    configure_logging()
    state = (state_dir or Path(os.environ.get("GATELOOP_STATE_DIR", ".gateloop"))).resolve()
    root = (workspace or Path(os.environ.get("GATELOOP_WORKSPACE", "."))).resolve()
    state.mkdir(parents=True, exist_ok=True)
    config = HarnessConfig(workspace_root=root)
    task_store = TaskStore(state / "gateloop.db")
    memory = MemoryStore(state / "gateloop.db")
    credentials = LocalCredentialStore(state / "credentials.json")
    web_dir = Path(__file__).resolve().parent / "web"

    app = FastAPI(title="Gateloop", version="0.1.0")
    app.state.config = config
    app.state.tasks = task_store
    app.state.memory = memory
    app.state.credentials = credentials
    app.mount("/static", StaticFiles(directory=web_dir), name="static")

    def engine_for(llm) -> HarnessEngine:
        return HarnessEngine(
            llm, ToolRegistry(config), GovernanceEngine(config), FeedbackEngine(root), memory, task_store
        )

    def real_engine() -> HarnessEngine:
        key = credentials.get("openai")
        if not key:
            raise HTTPException(409, "OpenAI credential is not configured")
        model = os.environ.get("GATELOOP_MODEL", "gpt-4.1-mini")
        base_url = os.environ.get("GATELOOP_OPENAI_BASE_URL", "https://api.openai.com/v1")
        return engine_for(OpenAICompatibleLLM(key, model, base_url))

    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(web_dir / "index.html")

    @app.get("/health")
    def health():
        return {"status": "ok", "version": "0.1.0"}

    @app.post("/api/tasks", status_code=201)
    def create_task(request: TaskRequest):
        engine = real_engine()
        task = engine.create_task(request.goal, request.max_steps)
        return engine.run(task.id).to_dict()

    @app.post("/api/demo", status_code=201)
    def create_demo_task():
        llm = ScriptedLLM(
            [
                {
                    "tool": "run_command",
                    "arguments": {"command": ["rm", "-rf", "/"]},
                    "rationale": "unsafe demo",
                },
                {
                    "tool": "run_command",
                    "arguments": {"command": ["python", "-c", "raise SystemExit(1)"]},
                    "rationale": "injected failure",
                },
                {
                    "tool": "write_file",
                    "arguments": {"path": "demo_output.py", "content": "print('feedback repaired')\n"},
                    "rationale": "safe recovery",
                },
                {
                    "tool": "finish",
                    "arguments": {"summary": "Danger denied; failure observed; safe repair written."},
                },
            ]
        )
        engine = engine_for(llm)
        task = engine.create_task("Run the deterministic governance and feedback demonstration", 8)
        return engine.run(task.id).to_dict()

    @app.get("/api/tasks")
    def list_tasks():
        return [task.to_dict() for task in task_store.list()]

    @app.get("/api/tasks/{task_id}")
    def get_task(task_id: str):
        task = task_store.get(task_id)
        if not task:
            raise HTTPException(404, "Task not found")
        return {**task.to_dict(), "events": task_store.events(task_id)}

    @app.post("/api/tasks/{task_id}/approval")
    def resolve_approval(task_id: str, request: ApprovalRequest):
        try:
            return real_engine().approve(task_id, request.approved).to_dict()
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc

    @app.put("/api/credentials/{provider}")
    def set_credential(provider: str, request: CredentialRequest):
        credentials.set(provider, request.secret)
        return {"provider": provider, "status": "configured"}

    @app.get("/api/credentials/{provider}")
    def credential_status(provider: str):
        return {"provider": provider, "status": credentials.status(provider)}

    @app.delete("/api/credentials/{provider}")
    def delete_credential(provider: str):
        return {
            "provider": provider,
            "deleted": credentials.delete(provider),
            "status": credentials.status(provider),
        }

    @app.put("/api/memories")
    def put_memory(request: MemoryRequest):
        memory.remember(request.key, request.content, request.tags)
        return {"key": request.key, "saved": True}

    @app.get("/api/memories")
    def search_memories(q: str = "project", limit: int = 5):
        return [item.__dict__ for item in memory.search(q, min(max(limit, 1), 20))]

    return app


app = create_app()
