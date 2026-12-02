"""Pytest verification suite for Book 1, Chapter 5 (examples & project)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

CH05_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH05_DIR / "project"
EXAMPLES_DIR = CH05_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


cart_mod = load_module(PROJECT_DIR / "cart.py", "b01_c05_cart")
m1 = load_module(PROJECT_DIR / "m1_cart_items.py", "b01_c05_m1")
m2 = load_module(PROJECT_DIR / "m2_snapshots.py", "b01_c05_m2")
ex_alias = load_module(
    EXAMPLES_DIR / "sticky_notes_aliasing.py", "b01_c05_ex_alias"
)
ex_eq = load_module(EXAMPLES_DIR / "identity_vs_equality.py", "b01_c05_ex_eq")
ex_copy = load_module(
    EXAMPLES_DIR / "shallow_vs_deep_copy.py", "b01_c05_ex_copy"
)
ex_cycle = load_module(
    EXAMPLES_DIR / "reference_cycle_demo.py", "b01_c05_ex_cycle"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "mutable_default_bug.py", "b01_c05_ex_bug"
)


def test_none_default_produces_independent_carts() -> None:
    hana = cart_mod.ShoppingCart("Hana Sato")
    kenji = cart_mod.ShoppingCart("Kenji Mori")
    hana.add_item(cart_mod.CartItem("TEA-01", "Uji Matcha", 1_200, 1))

    assert hana.items is not kenji.items
    assert len(hana.items) == 1
    assert kenji.items == []


def test_shallow_snapshot_leaks_price_change_while_deep_isolates() -> None:
    cart = cart_mod.ShoppingCart("Hana Sato")
    cart.add_item(cart_mod.CartItem("TEA-01", "Uji Matcha", 1_200, 2))

    shallow = cart.shallow_snapshot()
    deep = cart.deep_snapshot()

    assert shallow.items is not cart.items
    assert shallow.items[0] is cart.items[0]
    assert deep.items[0] is not cart.items[0]

    cart.update_price("TEA-01", 1_500)

    assert cart.total_yen() == 3_000
    assert shallow.total_yen() == 3_000  # Leaked via shared CartItem!
    assert deep.total_yen() == 2_400  # Completely isolated!


def test_diff_carts_tracks_add_remove_price_and_qty() -> None:
    cart = cart_mod.ShoppingCart("Hana Sato")
    cart.add_item(cart_mod.CartItem("TEA-01", "Uji Matcha", 1_200, 2))
    cart.add_item(cart_mod.CartItem("CUP-02", "Ceramic Teacup", 1_800, 1))

    before = cart.deep_snapshot()

    cart.update_price("TEA-01", 1_500)
    cart.update_quantity("TEA-01", 3)
    cart.remove_item("CUP-02")
    cart.add_item(cart_mod.CartItem("SWT-03", "Yuzu Mochi", 650, 2))

    changes = cart_mod.diff_carts(before, cart)
    assert any("PRICE" in line and "TEA-01" in line for line in changes)
    assert any("QTY" in line and "TEA-01" in line for line in changes)
    assert any("REMOVED" in line and "CUP-02" in line for line in changes)
    assert any("ADDED" in line and "SWT-03" in line for line in changes)

    report = cart_mod.render_diff_report(before, cart)
    assert "BEFORE: ¥4,200" in report
    assert "AFTER: ¥5,800" in report
    assert "DELTA: +¥1,600" in report


def test_add_existing_sku_merges_quantity_and_missing_raises() -> None:
    cart = cart_mod.ShoppingCart("Hana Sato")
    cart.add_item(cart_mod.CartItem("TEA-01", "Uji Matcha", 1_200, 1))
    cart.add_item(cart_mod.CartItem("tea-01", "Uji Matcha", 1_200, 2))
    assert len(cart.items) == 1
    assert cart.items[0].quantity == 3

    with pytest.raises(KeyError):
        cart.remove_item("MISSING-99")
    with pytest.raises(KeyError):
        cart.update_price("MISSING-99", 500)


def test_examples_and_milestones() -> None:
    c1 = ex_eq.Coupon("SAVE")
    c2 = ex_eq.Coupon("SAVE")
    assert c1 == c2
    assert c1 is not c2
    assert ex_eq.apply_discount(2000, None) == 2000
    assert ex_eq.apply_discount(2000, c1) == 1500

    # Cycle deep copy succeeds cleanly
    ex_cycle.main()
    ex_alias.main()
    ex_copy.main()

    # Milestones
    c_m1 = m1.ShoppingCart("Hana")
    c_m1.add_item(m1.CartItem("A", "Tea", 500, 2))
    assert c_m1.total_yen() == 1_000

    c_m2 = m2.ShoppingCart("Hana")
    c_m2.add_item(m2.CartItem("A", "Tea", 500, 2))
    d2 = c_m2.deep_snapshot()
    c_m2.update_price("A", 900)
    assert d2.total_yen() == 1_000


def test_debugging_lab_mutable_default_leaks_across_carts() -> None:
    # Clear the shared default list in case test is run repeatedly
    defaults = ex_bug.BrokenCart.__init__.__defaults__
    assert defaults is not None
    defaults[0].clear()

    with pytest.raises(AssertionError, match="Mutable default leaked"):
        ex_bug.trigger_bug()
