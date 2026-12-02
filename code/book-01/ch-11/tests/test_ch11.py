"""Pytest verification suite for Book 1, Chapter 11 (examples & project)."""

from __future__ import annotations

import importlib.util
import sys
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

CH11_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH11_DIR / "project"
EXAMPLES_DIR = CH11_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


catalog = load_module(PROJECT_DIR / "catalog.py", "b01_c11_catalog")
m1 = load_module(PROJECT_DIR / "m1_price_value.py", "b01_c11_m1")
m2 = load_module(PROJECT_DIR / "m2_product_and_line.py", "b01_c11_m2")
m3 = load_module(PROJECT_DIR / "m3_order_aggregate.py", "b01_c11_m3")
ex_manual = load_module(
    EXAMPLES_DIR / "manual_vs_dataclass.py", "b01_c11_ex_manual"
)
ex_vve = load_module(EXAMPLES_DIR / "value_vs_entity.py", "b01_c11_ex_vve")
ex_opts = load_module(
    EXAMPLES_DIR / "dataclass_options.py", "b01_c11_ex_opts"
)
ex_shallow = load_module(
    EXAMPLES_DIR / "shallow_immutability_trap.py", "b01_c11_ex_shallow"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "mutable_default_bug.py", "b01_c11_ex_bug"
)


def test_price_value_object_equality_hashing_and_immutability() -> None:
    p1 = catalog.Price(1800, " jpy ")
    p2 = catalog.Price(1800, "JPY")
    assert p1 == p2
    assert hash(p1) == hash(p2)
    assert len({p1, p2}) == 1
    assert p1.scale(3) == catalog.Price(5400, "JPY")

    with pytest.raises(FrozenInstanceError):
        p1.amount_yen = 9999


@pytest.mark.parametrize(
    ("amount", "currency"),
    [
        (-1, "JPY"),
        (100, "JP"),
        (100, "123"),
        (100, "   "),
    ],
)
def test_price_rejects_invalid_inputs(amount: int, currency: str) -> None:
    with pytest.raises(ValueError):
        catalog.Price(amount, currency)


def test_product_entity_identity_by_sku() -> None:
    p_old = catalog.Product("sku-101", "Mug", "Kitchen", catalog.Price(1800))
    p_new = catalog.Product(
        "SKU-101", "Ceramic Mug v2", "Kitchen", catalog.Price(2200)
    )
    other = catalog.Product("SKU-202", "Mug", "Kitchen", catalog.Price(1800))
    assert p_old == p_new
    assert p_old != other


def test_order_default_factory_isolates_instances() -> None:
    mug = catalog.Product("SKU-101", "Mug", "Kitchen", catalog.Price(1800))
    ord_a = catalog.Order("ORD-1", "Hana")
    ord_b = catalog.Order("ORD-2", "Kenji")
    ord_a.add_item(mug, 2)
    assert len(ord_a.lines) == 1
    assert len(ord_b.lines) == 0


def test_order_totals_categories_and_receipt() -> None:
    mug = catalog.Product(
        "sku-101", "Ceramic Mug", "Kitchen", catalog.Price(1800)
    )
    kettle = catalog.Product(
        "sku-105", "Pour-Over Kettle", "Kitchen", catalog.Price(6400)
    )
    beans = catalog.Product(
        "sku-204", "House Roast 250g", "Coffee", catalog.Price(1450)
    )
    order = catalog.Order("ord-9001", "Hana Sato")
    order.add_item(mug, 2)  # 3600
    order.add_item(beans, 3)  # 4350
    order.add_item(kettle, 1)  # 6400

    assert order.item_count() == 6
    assert order.total_yen() == 14350
    assert catalog.totals_by_category(order) == {
        "Kitchen": 10000,
        "Coffee": 4350,
    }
    receipt = catalog.render_order_receipt(order)
    assert "ORD-9001" in receipt
    assert "¥14,350" in receipt


def test_order_line_rejects_non_positive_quantity() -> None:
    mug = catalog.Product("SKU-101", "Mug", "Kitchen", catalog.Price(1800))
    with pytest.raises(ValueError):
        catalog.OrderLine(mug, 0)
    with pytest.raises(ValueError):
        catalog.OrderLine(mug, -2)


def test_examples_and_milestones() -> None:
    assert ex_manual.Price(1800) == ex_manual.Price(1800, "JPY")
    assert ex_vve.Price(2500) == ex_vve.Price(2500)
    label = ex_opts.ShippingLabel(recipient="Hana", postal_code="100-0001")
    assert label.priority is False
    safe = ex_shallow.SafeBundle("B1", ("a", "b"))
    assert hash(safe) == hash(ex_shallow.SafeBundle("B1", ("a", "b")))
    assert m1.Price(1800).scale(2).amount_yen == 3600
    assert (
        m2.OrderLine(m2.Product("s1", "Mug", "Kitchen", m2.Price(1000)), 3)
        .line_total()
        .amount_yen
        == 3000
    )
    ord3 = m3.Order("o1", "Hana")
    ord3.add_item(m3.Product("s1", "Mug", "Kitchen", m3.Price(1000)), 2)
    assert ord3.total_yen() == 2000


def test_debugging_lab_errors() -> None:
    with pytest.raises(ValueError, match="mutable default"):
        ex_bug.trigger_mutable_default_bug()
    with pytest.raises(FrozenInstanceError):
        ex_bug.trigger_frozen_mutation_bug()
