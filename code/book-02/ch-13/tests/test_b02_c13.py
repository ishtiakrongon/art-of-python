"""Pytest verification suite for Book 2, Chapter 13."""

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


ti = load_module(PROJECT_DIR / "tree_index.py", "b02_c13_tree_index")
m1 = load_module(PROJECT_DIR / "m1_composite_org.py", "b02_c13_m1")
m2 = load_module(PROJECT_DIR / "m2_lazy_tree_iterator.py", "b02_c13_m2")
m3 = load_module(PROJECT_DIR / "m3_generic_bst_index.py", "b02_c13_m3")
ex_menu = load_module(EXAMPLES_DIR / "composite_menu.py", "b02_c13_ex_menu")
ex_bst = load_module(EXAMPLES_DIR / "bst_traversals.py", "b02_c13_ex_bst")
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "recursive_bst_overflow_bug.py",
    "b02_c13_ex_bug",
)


def test_composite_uniform_budget_headcount_and_iteration() -> None:
    leaf = ti.StaffLeaf(104, "Hana Sato", "Lead Clerk", 320_000)
    assert leaf.total_budget() == 320_000
    assert leaf.headcount() == 1
    assert list(leaf) == [leaf]

    dept = ti.DepartmentGroup("Front Desk")
    dept.add(leaf)
    dept.add(ti.StaffLeaf(102, "Yuki Tanaka", "Concierge", 290_000))

    hotel = ti.DepartmentGroup("Sakura Hotel")
    hotel.add(ti.StaffLeaf(101, "Ren Takahashi", "GM", 520_000))
    hotel.add(dept)

    assert hotel.headcount() == 3
    assert hotel.total_budget() == 1_130_000
    assert [s.employee_id for s in hotel] == [101, 104, 102]


def test_composite_rejects_invalid_staff_and_department_inputs() -> None:
    with pytest.raises(ValueError, match="positive"):
        ti.StaffLeaf(0, "Hana", "Clerk", 200_000)
    with pytest.raises(ValueError, match="non-negative"):
        ti.StaffLeaf(10, "Hana", "Clerk", -1)
    with pytest.raises(ValueError, match="blank"):
        ti.DepartmentGroup("   ")


def test_bst_insert_update_get_and_traversal_parity() -> None:
    bst = ti.BinarySearchTree()
    entries = [(40, "D"), (20, "B"), (60, "F"), (10, "A"), (30, "C")]
    for k, v in entries:
        bst.insert(k, v)

    # Updating an existing key preserves size and replaces value
    bst.insert(20, "B-updated")
    assert len(bst) == 5
    assert bst.get(20) == "B-updated"
    assert bst.get(999) is None

    rec = list(bst.inorder_recursive())
    itr = list(bst.inorder_iterative())
    assert rec == itr
    assert [k for k, _ in itr] == [10, 20, 30, 40, 60]


def test_iterative_bst_survives_deep_skewed_tree() -> None:
    bst = ti.BinarySearchTree()
    count = 1_500
    for key in range(count):
        bst.insert(key, f"v-{key}")

    assert len(bst) == count
    assert bst.get(1_499) == "v-1499"
    keys = [k for k, _ in bst.inorder_iterative()]
    assert keys == list(range(count))


def test_build_staff_index_sorts_nested_org_tree() -> None:
    dept = ti.DepartmentGroup("Ops")
    dept.add(ti.StaffLeaf(105, "Kenji", "Lead", 280_000))
    dept.add(ti.StaffLeaf(101, "Ren", "GM", 520_000))
    dept.add(ti.StaffLeaf(103, "Aoi", "Clerk", 260_000))

    index = ti.build_staff_index(dept)
    assert [k for k, _ in index] == [101, 103, 105]
    found = index.get(103)
    assert found is not None and found.name == "Aoi"


def test_examples_and_milestones() -> None:
    group = ex_menu.MenuGroup(
        "Set",
        [ex_menu.MenuItem("Tea", 500), ex_menu.MenuItem("Cake", 700)],
    )
    assert group.total_price() == 1_200
    assert [i.name for i in group] == ["Tea", "Cake"]

    root = None
    for val in (30, 10, 50, 20):
        root = ex_bst.insert(root, val)
    assert list(ex_bst.inorder_recursive(root)) == [10, 20, 30, 50]
    assert list(ex_bst.inorder_iterative(root)) == [10, 20, 30, 50]

    d1 = m1.DepartmentGroup("D")
    d1.add(m1.StaffLeaf(1, "A", "R", 100))
    assert d1.total_budget() == 100
    d2 = m2.DepartmentGroup("D")
    d2.add(m2.StaffLeaf(1, "A", "R", 100))
    assert len(list(d2)) == 1
    b3 = m3.BinarySearchTree()
    b3.insert(2, "b")
    b3.insert(1, "a")
    assert list(b3) == [(1, "a"), (2, "b")]


def test_debugging_lab_recursive_bst_hits_recursion_error() -> None:
    with pytest.raises(RecursionError):
        ex_bug.trigger_bug(depth=1_500)
