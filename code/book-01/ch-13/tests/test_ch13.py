"""Pytest verification suite for Book 1, Chapter 13 (examples & project)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

CH13_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH13_DIR / "project"
EXAMPLES_DIR = CH13_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


repo_mod = load_module(PROJECT_DIR / "repository.py", "b01_c13_repository")
m1 = load_module(PROJECT_DIR / "m1_protocol_and_bounds.py", "b01_c13_m1")
m2 = load_module(PROJECT_DIR / "m2_generic_repository.py", "b01_c13_m2")
m3 = load_module(PROJECT_DIR / "m3_predicates_and_self.py", "b01_c13_m3")
ex_pep695 = load_module(
    EXAMPLES_DIR / "pep695_basics.py", "b01_c13_ex_pep695"
)
ex_var = load_module(EXAMPLES_DIR / "variance_intuition.py", "b01_c13_ex_var")
ex_self = load_module(
    EXAMPLES_DIR / "self_overload_typeddict.py", "b01_c13_ex_self"
)
ex_649 = load_module(EXAMPLES_DIR / "pep649_deferred.py", "b01_c13_ex_649")
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "type_mismatch_static.py", "b01_c13_ex_bug"
)


def test_generic_repository_crud_and_errors() -> None:
    rooms = repo_mod.InMemoryRepository()
    r1 = repo_mod.Room("R-101", 1, "Standard", clean=True)
    r2 = repo_mod.Room("R-204", 2, "Deluxe", clean=False)

    rooms.add(r1)
    rooms.add(r2)
    assert rooms.count() == 2
    assert rooms.get("R-101") == r1
    assert rooms.get("R-999", strict=False) is None

    with pytest.raises(repo_mod.DuplicateEntityError):
        rooms.add(r1)
    with pytest.raises(repo_mod.EntityNotFoundError):
        rooms.get("R-999")

    deleted = rooms.delete("R-101")
    assert deleted == r1
    assert rooms.count() == 1
    with pytest.raises(repo_mod.EntityNotFoundError):
        rooms.delete("R-101")


def test_add_many_is_atomic_on_duplicate() -> None:
    guests = repo_mod.InMemoryRepository()
    g1 = repo_mod.Guest("G-01", "Hana Sato", vip=True)
    guests.add(g1)

    g2 = repo_mod.Guest("G-02", "Kenji Mori")
    with pytest.raises(repo_mod.DuplicateEntityError):
        guests.add_many([g2, g1])

    # add_many validates before mutating, so G-02 must NOT be added
    assert guests.count() == 1
    assert guests.get("G-02", strict=False) is None


def test_find_where_and_snapshot() -> None:
    rooms = repo_mod.InMemoryRepository().add_many(
        [
            repo_mod.Room("R-101", 1, "Standard", clean=True),
            repo_mod.Room("R-204", 2, "Deluxe", clean=False),
        ]
    )
    guests = repo_mod.InMemoryRepository().add_many(
        [
            repo_mod.Guest("G-01", "Hana Sato", vip=True),
            repo_mod.Guest("G-02", "Kenji Mori", vip=False),
        ]
    )
    snap = repo_mod.build_snapshot(rooms, guests)
    assert snap == {
        "total_rooms": 2,
        "dirty_room_ids": ["R-204"],
        "vip_guest_names": ["Hana Sato"],
    }


def test_examples_and_milestones() -> None:
    rooms = [ex_pep695.Room("R-1", 1), ex_pep695.Room("R-2", 2)]
    assert ex_pep695.first(rooms).id == "R-1"
    assert ex_pep695.index_by_id(rooms)["R-2"].floor == 2

    dogs = [ex_var.Dog("Mochi", "Shiba")]
    assert ex_var.count_animals(dogs) == 1
    assert ex_var.apply_to_dogs(dogs, ex_var.describe_animal) == [
        "Animal(Mochi)"
    ]

    q = ex_self.RoomQueryBuilder().where("a").on_floor(2)
    assert isinstance(q, ex_self.RoomQueryBuilder)
    assert q.filters == ["a", "floor == 2"]

    node = ex_649.RoomNode("R-1", wing=ex_649.WingTag("West"))
    assert node.wing is not None and node.wing.label == "West"

    assert "Room" in m1.inspect_entity(m1.Room("R-1", 1, "Std"))
    r_m2 = m2.InMemoryRepository()
    r_m2.add(m2.Room("R-1", 1, "Std"))
    assert len(r_m2.list_all()) == 1
    r_m3 = m3.InMemoryRepository().add_many([m3.Room("R-1", 1, clean=False)])
    assert len(r_m3.find_where(lambda r: not r.clean)) == 1


def test_debugging_lab_invariance_and_erasure() -> None:
    with pytest.raises(AttributeError, match="bark"):
        ex_bug.trigger_invariance_bug()
    with pytest.raises(TypeError, match="Subscripted generics"):
        ex_bug.trigger_runtime_erasure_bug()
