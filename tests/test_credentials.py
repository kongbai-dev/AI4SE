import logging

from gateloop.credentials import LocalCredentialStore
from gateloop.observability import RedactingFilter


def test_credential_crud_never_returns_secret_in_status(tmp_path):
    store = LocalCredentialStore(tmp_path / "credentials.json")
    store.set("openai", "sk-super-secret-value")
    assert store.status("openai") == "configured"
    assert store.get("openai") == "sk-super-secret-value"
    assert store.delete("openai")
    assert store.status("openai") == "not_configured"


def test_log_filter_redacts_api_keys():
    record = logging.LogRecord("test", logging.INFO, "", 0, "api_key=sk-super-secret-value", (), None)
    assert RedactingFilter().filter(record)
    assert "super-secret" not in record.getMessage()
    assert "[REDACTED]" in record.getMessage()
