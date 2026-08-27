from pathlib import Path

from gateloop.memory import MemoryStore


def test_memory_upsert_search_and_forget(tmp_path: Path):
    store = MemoryStore(tmp_path / "memory.db")
    store.remember("tests", "Use pytest for all deterministic tests", "quality python")
    store.remember("style", "Use black formatting", "python")
    assert store.search("pytest deterministic")[0].key == "tests"
    store.remember("tests", "Use pytest and no network", "quality")
    assert store.search("network")[0].content.endswith("no network")
    assert store.forget("tests")
    assert store.search("network") == []


def test_blank_memory_is_rejected(tmp_path: Path):
    store = MemoryStore(tmp_path / "memory.db")
    try:
        store.remember("", "content")
    except ValueError as exc:
        assert "must not be blank" in str(exc)
    else:
        raise AssertionError("blank key should fail")
