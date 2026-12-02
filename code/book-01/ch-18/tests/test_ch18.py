"""Pytest verification suite for Book 1, Chapter 18 (Capstone & examples)."""

from __future__ import annotations

import importlib
import importlib.util
import json
import sys
from pathlib import Path

import pytest

CH18_DIR = Path(__file__).resolve().parent.parent
PACKAGE_DIR = CH18_DIR / "project" / "housekeeping"
EXAMPLES_DIR = CH18_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def load_housekeeping_package():
    pkg_name = "b01_c18_housekeeping"
    spec = importlib.util.spec_from_file_location(
        pkg_name,
        PACKAGE_DIR / "__init__.py",
        submodule_search_locations=[str(PACKAGE_DIR)],
    )
    assert spec is not None and spec.loader is not None
    package = importlib.util.module_from_spec(spec)
    sys.modules[pkg_name] = package
    spec.loader.exec_module(package)
    return package


hk = load_housekeeping_package()
hk_cli = importlib.import_module("b01_c18_housekeeping.cli")
ex_sm = load_module(EXAMPLES_DIR / "state_machine_demo.py", "b01_c18_ex_sm")
ex_json = load_module(
    EXAMPLES_DIR / "json_roundtrip_demo.py", "b01_c18_ex_json"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "leaky_persistence_bug.py", "b01_c18_ex_bug"
)


@pytest.fixture(params=["memory", "json"])
def service(request: pytest.FixtureRequest, tmp_path: Path):
    """Run every contract test against BOTH InMemory and JSON repos."""
    if request.param == "memory":
        repo = hk.InMemoryTaskRepository()
    else:
        repo = hk.JsonTaskRepository(tmp_path / "housekeeping.json")
    return hk.HousekeepingService(repo)


def test_full_happy_path_state_machine(service) -> None:
    created = service.create_task("501", priority=1, notes="VIP check-in")
    assert created.status == hk.TaskStatus.DIRTY
    assert created.assigned_to is None

    assigned = service.assign_task("501", "Hana Sato")
    assert assigned.status == hk.TaskStatus.ASSIGNED
    assert assigned.assigned_to == "Hana Sato"

    started = service.start_task("501")
    assert started.status == hk.TaskStatus.IN_PROGRESS

    inspecting = service.submit_for_inspection("501")
    assert inspecting.status == hk.TaskStatus.INSPECTING

    cleaned = service.approve_task("501")
    assert cleaned.status == hk.TaskStatus.CLEAN


def test_supervisor_rejection_resets_to_dirty_and_allows_rework(
    service,
) -> None:
    service.create_task("302", priority=2)
    service.assign_task("302", "Kenji Mori")
    service.start_task("302")
    service.submit_for_inspection("302")

    rejected = service.reject_task("302", "Mirror needs polish")
    assert rejected.status == hk.TaskStatus.DIRTY
    assert rejected.assigned_to is None
    assert rejected.notes == "Mirror needs polish"

    # Re-assign and complete cleanly
    reassigned = service.assign_task("302", "Yuki Tanaka")
    assert reassigned.status == hk.TaskStatus.ASSIGNED
    assert reassigned.assigned_to == "Yuki Tanaka"


def test_illegal_transitions_raise_and_preserve_state(service) -> None:
    service.create_task("401", priority=2)

    # Cannot skip directly from DIRTY -> IN_PROGRESS or CLEAN
    with pytest.raises(hk.InvalidTransitionError):
        service.start_task("401")
    with pytest.raises(hk.InvalidTransitionError):
        service.approve_task("401")

    # Assign -> cannot assign again without corrupting assignee!
    service.assign_task("401", "Hana Sato")
    with pytest.raises(hk.InvalidTransitionError):
        service.assign_task("401", "Kenji Mori")

    # Verify failed transition did NOT overwrite assigned_to!
    still_hana = service.priority_queue()[0]
    assert still_hana.assigned_to == "Hana Sato"
    assert still_hana.status == hk.TaskStatus.ASSIGNED

    # Start -> cannot skip inspection directly to CLEAN
    service.start_task("401")
    with pytest.raises(hk.InvalidTransitionError):
        service.approve_task("401")

    # Complete -> CLEAN is terminal
    service.submit_for_inspection("401")
    service.approve_task("401")
    with pytest.raises(hk.InvalidTransitionError):
        service.assign_task("401", "Yuki Tanaka")


def test_duplicate_and_missing_room_errors(service) -> None:
    service.create_task("101", priority=3)
    with pytest.raises(hk.DuplicateRoomTaskError):
        service.create_task("101", priority=1)

    with pytest.raises(hk.TaskNotFoundError):
        service.assign_task("999", "Hana Sato")


def test_priority_queue_ordering_and_clean_filter(service) -> None:
    service.create_task("305", priority=2)
    service.create_task("102", priority=1)
    service.create_task("101", priority=1)
    service.create_task("410", priority=4)

    # Mark 101 as CLEAN
    service.assign_task("101", "Hana Sato")
    service.start_task("101")
    service.submit_for_inspection("101")
    service.approve_task("101")

    active_rooms = [t.room_number for t in service.priority_queue()]
    assert active_rooms == ["102", "305", "410"]

    all_rooms = [
        t.room_number for t in service.priority_queue(include_clean=True)
    ]
    assert all_rooms == ["101", "102", "305", "410"]


def test_json_repository_roundtrip_and_corrupt_file_handling(
    tmp_path: Path,
) -> None:
    store = tmp_path / "nested" / "tasks.json"
    repo_a = hk.JsonTaskRepository(store)
    svc_a = hk.HousekeepingService(repo_a)
    svc_a.create_task("501", priority=1, notes="VIP")
    svc_a.assign_task("501", "Hana Sato")

    # Fresh repository instance reading the same file from disk
    repo_b = hk.JsonTaskRepository(store)
    loaded = repo_b.get("501")
    assert loaded is not None
    assert loaded.status == hk.TaskStatus.ASSIGNED
    assert loaded.assigned_to == "Hana Sato"
    assert repo_b.delete("501") is True
    assert repo_b.delete("501") is False

    # Corrupt JSON syntax -> PersistenceError (NOT raw JSONDecodeError!)
    store.write_text("{broken json", encoding="utf-8")
    with pytest.raises(hk.PersistenceError, match="Failed to read"):
        repo_b.list_all()

    # Valid JSON but wrong top-level shape -> PersistenceError
    store.write_text('{"room": "501"}', encoding="utf-8")
    with pytest.raises(hk.PersistenceError, match="expected a JSON list"):
        repo_b.list_all()

    # Valid JSON list but invalid domain status -> PersistenceError
    store.write_text(
        json.dumps(
            [{"room_number": "501", "priority": 1, "status": "BOGUS"}]
        ),
        encoding="utf-8",
    )
    with pytest.raises(hk.PersistenceError, match="Invalid task record"):
        repo_b.list_all()


def test_cli_board_rendering_and_shift_demo() -> None:
    repo = hk.InMemoryTaskRepository()
    svc = hk.HousekeepingService(repo)
    output = hk_cli.run_shift_demo(svc)

    assert "SAKURA HOTEL" in output
    assert "501" in output
    assert "CLEAN" in output
    assert "IN_PROGRESS" in output
    assert "Hana Sato" in output
    assert "Total displayed: 3" in output


def test_examples_and_debugging_lab_bugs(tmp_path: Path) -> None:
    assert ex_sm.can_transition(
        ex_sm.TaskStatus.DIRTY, ex_sm.TaskStatus.ASSIGNED
    )
    assert not ex_sm.can_transition(
        ex_sm.TaskStatus.DIRTY, ex_sm.TaskStatus.CLEAN
    )

    demo_file = tmp_path / "demo.json"
    ex_json.save_records(demo_file, [{"room": "201"}])
    assert ex_json.load_records(demo_file) == [{"room": "201"}]

    with pytest.raises(AssertionError, match="State corrupted"):
        ex_bug.trigger_mutate_before_validate_bug(tmp_path / "bug1.json")

    with pytest.raises(json.JSONDecodeError):
        ex_bug.trigger_leaky_json_bug(tmp_path / "bug2.json")
