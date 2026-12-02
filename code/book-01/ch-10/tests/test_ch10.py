"""Pytest verification suite for Book 1, Chapter 10 (incl. Contract Suite)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

CH10_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH10_DIR / "project"
EXAMPLES_DIR = CH10_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


m1 = load_module(PROJECT_DIR / "m1_protocol_and_memory.py", "b01_c10_m1")
storage = load_module(PROJECT_DIR / "storage.py", "b01_c10_storage")
ex_abc = load_module(EXAMPLES_DIR / "abc_nominal_demo.py", "b01_c10_ex_abc")
ex_proto = load_module(
    EXAMPLES_DIR / "protocol_structural_demo.py", "b01_c10_ex_proto"
)
ex_rc = load_module(
    EXAMPLES_DIR / "runtime_checkable_limit.py", "b01_c10_ex_rc"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "incomplete_abc_bug.py", "b01_c10_ex_bug"
)


# --- Shared Contract Test Suite (runs identically on BOTH adapters!) ---


@pytest.fixture(params=["memory", "json"])
def store(request: pytest.FixtureRequest, tmp_path: Path):
    if request.param == "memory":
        return storage.InMemoryStore()
    return storage.JsonFileStore(tmp_path / "nested" / "store.json")


def test_contract_get_missing_returns_none(store) -> None:
    assert isinstance(store, storage.KeyValueStore)
    assert store.get("missing") is None
    assert store.keys() == []


def test_contract_set_overwrite_and_sorted_keys(store) -> None:
    store.set("305", "VIP basket")
    store.set("201", "Extra towels")
    assert store.get("201") == "Extra towels"
    assert store.keys() == ["201", "305"]

    store.set("201", "Extra pillows")
    assert store.get("201") == "Extra pillows"


def test_contract_delete_idempotency(store) -> None:
    store.set("201", "Note")
    assert store.delete("201") is True
    assert store.get("201") is None
    assert store.delete("201") is False


def test_contract_empty_key_rejected(store) -> None:
    with pytest.raises(ValueError, match="key must not be empty"):
        store.set("", "value")


def test_note_service_works_identically_with_any_store(store) -> None:
    service = storage.NoteService(store)
    service.save_note("305", "VIP fruit basket")
    service.save_note("201", "Late checkout")

    assert service.list_noted_rooms() == ["201", "305"]
    assert service.read_note("201") == "Late checkout"
    board = service.render_notes_board()
    assert "Room 201  | Late checkout" in board
    assert "Active notes: 2" in board

    assert service.clear_note("201") is True
    assert service.clear_note("201") is False
    assert service.list_noted_rooms() == ["305"]


def test_json_file_store_persists_across_instances(tmp_path: Path) -> None:
    path = tmp_path / "notes.json"
    writer = storage.JsonFileStore(path)
    writer.set("401", "Quiet floor requested")

    reader = storage.JsonFileStore(path)
    assert reader.get("401") == "Quiet floor requested"


def test_note_service_rejects_blank_inputs() -> None:
    service = storage.NoteService(storage.InMemoryStore())
    with pytest.raises(ValueError):
        service.save_note("   ", "Valid note")
    with pytest.raises(ValueError):
        service.save_note("201", "   ")


def test_m1_and_examples() -> None:
    svc = m1.NoteService(m1.InMemoryStore())
    svc.save_note("201", "Extra pillows")
    assert svc.read_note("201") == "Extra pillows"
    assert svc.clear_note("201") is True

    d_store = ex_abc.DictStore()
    d_store.set("201", "OK")
    assert d_store.get_or_default("201", "none") == "OK"
    assert d_store.get_or_default("999", "none") == "none"

    cache = ex_proto.MemoryCache({"201": "Late"})
    assert ex_proto.read_room_note(cache, "201") == "Late"
    assert ex_proto.read_room_note(cache, "999") == "(empty)"

    # Proves @runtime_checkable only inspects method existence, not signature!
    assert ex_rc.is_runtime_store(ex_rc.BadSignatureStore()) is True


def test_debugging_lab_incomplete_abc_raises_type_error() -> None:
    with pytest.raises(TypeError, match="abstract class IncompleteStore"):
        ex_bug.trigger_bug()
