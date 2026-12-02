"""Pytest verification suite for Book 1, Chapter 15 (examples & project)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

CH15_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH15_DIR / "project"
EXAMPLES_DIR = CH15_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


val = load_module(PROJECT_DIR / "validator.py", "b01_c15_validator")
m1 = load_module(PROJECT_DIR / "m1_manual_properties.py", "b01_c15_m1")
m2 = load_module(PROJECT_DIR / "m2_reusable_descriptors.py", "b01_c15_m2")
m3 = load_module(PROJECT_DIR / "m3_slotted_descriptors.py", "b01_c15_m3")
ex_desc = load_module(
    EXAMPLES_DIR / "descriptor_basics.py", "b01_c15_ex_desc"
)
ex_lookup = load_module(
    EXAMPLES_DIR / "lookup_precedence_demo.py", "b01_c15_ex_lookup"
)
ex_slots = load_module(
    EXAMPLES_DIR / "slots_memory_demo.py", "b01_c15_ex_slots"
)
ex_new = load_module(
    EXAMPLES_DIR / "new_and_init_subclass.py", "b01_c15_ex_new"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "shared_descriptor_bug.py", "b01_c15_ex_bug"
)


def test_descriptors_isolate_instances_and_validate() -> None:
    b1 = val.RoomBooking("  Hana Sato ", "R-301", 3, 2)
    b2 = val.RoomBooking("Kenji Mori", "R-204", 5, 1)

    assert b1.guest_name == "Hana Sato"
    assert b2.guest_name == "Kenji Mori"
    assert b1.nights == 3
    assert b2.nights == 5
    assert isinstance(val.RoomBooking.nights, val.BoundedInt)
    assert b1.to_dict() == {
        "guest_name": "Hana Sato",
        "room_code": "R-301",
        "nights": 3,
        "guests": 2,
    }


@pytest.mark.parametrize(
    ("guest", "room", "nights", "guests", "exc"),
    [
        ("   ", "R-101", 2, 1, ValueError),
        ("A" * 51, "R-101", 2, 1, ValueError),
        ("Hana", "R-101", 0, 1, ValueError),
        ("Hana", "R-101", 31, 1, ValueError),
        ("Hana", "R-101", 2, 5, ValueError),
        ("Hana", "R-101", True, 1, TypeError),
        (123, "R-101", 2, 1, TypeError),
    ],
)
def test_validation_rejects_bad_values(
    guest: object,
    room: str,
    nights: object,
    guests: int,
    exc: type[Exception],
) -> None:
    with pytest.raises(exc):
        val.RoomBooking(guest, room, nights, guests)


def test_slotted_model_has_no_dict_and_blocks_typos() -> None:
    slt = val.SlottedRoomBooking("Hana Sato", "R-301", 2, 2)
    assert not hasattr(slt, "__dict__")
    assert slt.to_dict()["room_code"] == "R-301"
    with pytest.raises(AttributeError):
        slt.typo_field = "oops"


def test_post_construction_mutation_still_validated() -> None:
    b = val.RoomBooking("Hana Sato", "R-301", 3, 2)
    b.nights = 10
    assert b.nights == 10
    with pytest.raises(ValueError, match="between 1 and 30"):
        b.nights = 99
    assert b.nights == 10


def test_examples_and_milestones() -> None:
    room = ex_desc.Room("301", 2)
    assert ex_desc.Room.label.__get__(room, ex_desc.Room)() == (
        "Room 301 (cap 2)"
    )

    prec = ex_lookup.inspect_precedence()
    assert prec["data_attr"] == "FROM DATA DESCRIPTOR"
    assert prec["non_data_attr"] == "FROM INSTANCE DICT"
    assert prec["missing"] == "FALLBACK(does_not_exist)"

    std_b, slt_b = ex_slots.compare_footprints()
    assert slt_b < std_b

    assert ex_new.PositiveInt(7) + 3 == 10
    with pytest.raises(ValueError):
        ex_new.PositiveInt(0)
    assert {"csv", "json"} <= set(ex_new.ExportPlugin.registry.keys())

    assert m1.RoomBookingManual(" Hana ", "R-1", 2, 1).guest_name == "Hana"
    assert m2.RoomBooking(" Hana ", "R-1", 2, 1).guest_name == "Hana"
    s3 = m3.SlottedRoomBooking("Hana", "R-1", 2, 1)
    assert not hasattr(s3, "__dict__")


def test_debugging_lab_shared_descriptor_clobbers_state() -> None:
    # Both instances end up reading "Kenji Mori" due to storing on `self`!
    name_a, name_b = ex_bug.trigger_shared_descriptor_bug()
    assert name_a == "Kenji Mori"
    assert name_b == "Kenji Mori"
