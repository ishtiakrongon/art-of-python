"""Pytest verification suite for Book 1, Chapter 6."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

CH06_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH06_DIR / "project"
EXAMPLES_DIR = CH06_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


assignment = load_module(PROJECT_DIR / "assignment.py", "b01_c06_assignment")
m1 = load_module(PROJECT_DIR / "m1_entities.py", "b01_c06_m1")
m2 = load_module(PROJECT_DIR / "m2_indexed_board.py", "b01_c06_m2")
ex_god = load_module(EXAMPLES_DIR / "god_class_smell.py", "b01_c06_ex_god")
ex_rel = load_module(
    EXAMPLES_DIR / "relationships_showcase.py", "b01_c06_ex_rel"
)
ex_lookup = load_module(
    EXAMPLES_DIR / "lookup_comparison.py", "b01_c06_ex_lookup"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "duplicate_room_overwrite_bug.py",
    "b01_c06_ex_bug",
)


def _sample_board():
    board = assignment.AssignmentBoard("Morning Shift")
    board.register_room(assignment.Room("201", 2, "Deluxe Twin"))
    board.register_room(assignment.Room("202", 2, "Standard"))
    board.register_staff(
        assignment.StaffMember("S-01", "Hana Sato", "Housekeeping")
    )
    board.register_staff(
        assignment.StaffMember("S-02", "Kenji Mori", "Housekeeping")
    )
    return board


def test_assign_and_complete_updates_room_state() -> None:
    board = _sample_board()
    task = board.assign_room("201", "S-01", priority="high")
    assert task.task_id == "T-001"
    assert task.completed is False
    assert board.get_room("201").needs_cleaning is True

    board.complete_task("T-001")
    assert task.completed is True
    assert board.get_room("201").needs_cleaning is False
    assert [r.room_id for r in board.pending_rooms()] == ["202"]


def test_duplicate_room_and_staff_rejected() -> None:
    board = _sample_board()
    with pytest.raises(ValueError, match="Duplicate room_id"):
        board.register_room(assignment.Room("201", 2, "Suite"))
    with pytest.raises(ValueError, match="Duplicate staff_id"):
        board.register_staff(
            assignment.StaffMember("S-01", "Other", "Front Desk")
        )


def test_unknown_room_or_staff_raises_key_error() -> None:
    board = _sample_board()
    with pytest.raises(KeyError, match="Unknown room_id"):
        board.assign_room("999", "S-01")
    with pytest.raises(KeyError, match="Unknown staff_id"):
        board.assign_room("201", "S-99")
    with pytest.raises(KeyError, match="Unknown task_id"):
        board.complete_task("T-999")


def test_prevent_double_active_assignment_and_reassign_after_done() -> None:
    board = _sample_board()
    task1 = board.assign_room("201", "S-01")
    with pytest.raises(ValueError, match="already has active task"):
        board.assign_room("201", "S-02")

    board.complete_task(task1.task_id)
    board.get_room("201").mark_dirty()
    task2 = board.assign_room("201", "S-02")
    assert task2.task_id == "T-002"


def test_tasks_for_staff_and_report_output() -> None:
    board = _sample_board()
    board.assign_room("201", "S-01", priority="high")
    board.assign_room("202", "S-01", priority="low")

    hana_tasks = board.tasks_for_staff("S-01")
    assert len(hana_tasks) == 2
    assert board.tasks_for_staff("S-02") == []

    report = board.render_report()
    assert "SHIFT ASSIGNMENT BOARD — Morning Shift" in report
    assert "Hana Sato" in report
    assert "0/2 tasks completed" in report


def test_invalid_entity_and_priority_validation() -> None:
    with pytest.raises(ValueError):
        assignment.Room(" ", 2, "Standard")
    with pytest.raises(ValueError):
        assignment.Room("201", 0, "Standard")
    with pytest.raises(ValueError):
        assignment.StaffMember("S-01", "", "Housekeeping")
    board = _sample_board()
    with pytest.raises(ValueError, match="priority"):
        board.assign_room("201", "S-01", priority="urgent")


def test_milestones_and_examples() -> None:
    r = m1.Room("101", 1, "Single")
    r.mark_clean()
    assert r.needs_cleaning is False

    b2 = m2.AssignmentBoard("Evening")
    b2.register_room(m2.Room("101", 1, "Single"))
    assert b2.get_room("101").room_type == "Single"

    mgr = ex_god.BloatedHotelManager()
    mgr.add_room("201", 2)
    mgr.add_staff("S-01", "Hana")
    mgr.assign_cleaning("201", "S-01")
    assert mgr.count_tasks_for_staff("S-01") == 1

    std = ex_rel.CleaningStandard(15, 8)
    room = ex_rel.Room("201", beds=2)
    assert room.estimate_minutes(std) == 31
    order = ex_rel.CleaningOrder(
        room, ex_rel.StaffMember("S-01", "Hana"), ["Linens", "Bath"]
    )
    assert order.step_labels() == ("Linens", "Bath")

    rooms = [ex_lookup.SimpleRoom("201", 2), ex_lookup.SimpleRoom("202", 2)]
    idx = {rm.room_id: rm for rm in rooms}
    assert ex_lookup.find_room_linear(rooms, "202").room_id == "202"
    assert ex_lookup.find_room_indexed(idx, "202").room_id == "202"


def test_debugging_lab_silent_overwrite_raises_runtime_error() -> None:
    with pytest.raises(RuntimeError, match="Silent overwrite detected"):
        ex_bug.trigger_bug()
