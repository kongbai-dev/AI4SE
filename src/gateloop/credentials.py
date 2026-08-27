from __future__ import annotations

import json
import os
from abc import ABC, abstractmethod
from pathlib import Path


class CredentialStore(ABC):
    @abstractmethod
    def set(self, provider: str, secret: str) -> None: ...

    @abstractmethod
    def get(self, provider: str) -> str | None: ...

    @abstractmethod
    def delete(self, provider: str) -> bool: ...

    def status(self, provider: str) -> str:
        return "configured" if self.get(provider) else "not_configured"


class LocalCredentialStore(CredentialStore):
    """Local store with restrictive permissions; env vars take precedence at read time.

    This pragmatic fallback is intentionally documented as weaker than an OS keychain.
    Secrets are never returned by status/API endpoints or written to logs.
    """

    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _read(self) -> dict[str, str]:
        if not self.path.exists():
            return {}
        return json.loads(self.path.read_text(encoding="utf-8"))

    def _write(self, values: dict[str, str]) -> None:
        self.path.write_text(json.dumps(values), encoding="utf-8")
        try:
            os.chmod(self.path, 0o600)
        except OSError:
            pass

    def set(self, provider: str, secret: str) -> None:
        if not provider.strip() or not secret.strip():
            raise ValueError("Provider and secret must not be blank")
        values = self._read()
        values[provider] = secret
        self._write(values)

    def get(self, provider: str) -> str | None:
        env_name = f"GATELOOP_{provider.upper()}_API_KEY"
        return os.environ.get(env_name) or self._read().get(provider)

    def delete(self, provider: str) -> bool:
        values = self._read()
        existed = provider in values
        values.pop(provider, None)
        self._write(values)
        return existed


class InMemoryCredentialStore(CredentialStore):
    def __init__(self):
        self.values: dict[str, str] = {}

    def set(self, provider: str, secret: str) -> None:
        self.values[provider] = secret

    def get(self, provider: str) -> str | None:
        return self.values.get(provider)

    def delete(self, provider: str) -> bool:
        return self.values.pop(provider, None) is not None
