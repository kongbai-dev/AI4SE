from __future__ import annotations

import json
import urllib.error
import urllib.request
from abc import ABC, abstractmethod
from collections.abc import Iterable
from typing import Any


class LLMError(RuntimeError):
    pass


class LLMClient(ABC):
    @abstractmethod
    def complete(self, messages: list[dict[str, str]], tools: list[dict[str, Any]]) -> dict[str, Any]:
        """Return one action object; no agent loop may live in this adapter."""


class ScriptedLLM(LLMClient):
    """Deterministic LLM stub used by tests and the mechanism demo."""

    def __init__(self, responses: Iterable[dict[str, Any]]):
        self._responses = iter(responses)
        self.calls: list[list[dict[str, str]]] = []

    def complete(self, messages: list[dict[str, str]], tools: list[dict[str, Any]]) -> dict[str, Any]:
        self.calls.append([dict(message) for message in messages])
        try:
            return next(self._responses)
        except StopIteration as exc:
            raise LLMError("ScriptedLLM ran out of responses") from exc


class OpenAICompatibleLLM(LLMClient):
    """Thin single-completion adapter for OpenAI-compatible chat endpoints."""

    def __init__(self, api_key: str, model: str, base_url: str = "https://api.openai.com/v1"):
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")

    def complete(self, messages: list[dict[str, str]], tools: list[dict[str, Any]]) -> dict[str, Any]:
        schema_hint = (
            'Return JSON only: {"tool": <tool name or finish>, '
            '"arguments": {...}, "rationale": "short reason"}.'
        )
        body = json.dumps(
            {
                "model": self.model,
                "messages": [{"role": "system", "content": schema_hint}, *messages],
                "response_format": {"type": "json_object"},
                "temperature": 0,
            }
        ).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=body,
            method="POST",
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                payload = json.loads(response.read().decode("utf-8"))
            return json.loads(payload["choices"][0]["message"]["content"])
        except (urllib.error.URLError, KeyError, IndexError, json.JSONDecodeError) as exc:
            raise LLMError(f"LLM completion failed: {type(exc).__name__}") from exc
