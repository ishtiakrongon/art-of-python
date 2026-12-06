"""Tests for Fundamentals 101 — Module 5 (Functions, Scope, Recursion)."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

MOD_DIR = Path(__file__).resolve().parent.parent


def _load(module_name: str, filename: str) -> ModuleType:
    file_path = MOD_DIR / filename
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


examples = _load("f101_m05_examples", "examples.py")
solutions = _load("f101_m05_solutions", "solutions.py")


def test_examples_stay_and_defaults() -> None:
    # 3 * (12000 + 1500) = 40500; 10% tax = 4050 -> 44550
    assert examples.calculate_stay_total(3, 12_000, breakfast_yen=1_500) == (
        44_550
    )
    with pytest.raises(ValueError, match="positive"):
        examples.calculate_stay_total(0, 12_000)

    first = examples.add_amenity("Wi-Fi")
    second = examples.add_amenity("Slippers")
    assert first == ["Wi-Fi"]
    assert second == ["Slippers"]


def test_examples_variadic_scope_and_recursion() -> None:
    assert examples.sum_charges(1_000, 500, discount_yen=200) == 1_300
    assert examples.sum_charges(100, discount_yen=500) == 0
    header = examples.format_receipt_header("Stay", guest="Aoi", room="204")
    assert "guest: Aoi" in header
    assert examples.make_price_label(9_500) == "¥9,800"
    assert examples.circle_summary([1.0, 2.0])["count"] == 2.0
    assert examples.factorial_recursive(6) == 720
    assert examples.factorial_iterative(6) == 720
    assert examples.factorial_iterative(0) == 1


def test_solution_ex3_fixed_bookings() -> None:
    b1, count = solutions.record_booking("Hana", current_count=0)
    b2, count = solutions.record_booking("Ken", ["vip"], current_count=count)
    assert b1 == {"guest": "Hana", "tags": ["confirmed"]}
    assert b2 == {"guest": "Ken", "tags": ["vip", "confirmed"]}
    assert count == 2


def test_solution_ex4_parcel_summary() -> None:
    assert solutions.summarize_parcels() == {
        "count": 0,
        "total_g": 0,
        "billed_kg": 0,
        "fee_yen": 0,
    }
    assert solutions.summarize_parcels(400, 600) == {
        "count": 2,
        "total_g": 1000,
        "billed_kg": 1,
        "fee_yen": 700,
    }
    assert solutions.summarize_parcels(1_001, express=True) == {
        "count": 1,
        "total_g": 1001,
        "billed_kg": 2,
        "fee_yen": 1800,
    }
    with pytest.raises(ValueError, match="positive"):
        solutions.summarize_parcels(500, 0)
    with pytest.raises(ValueError, match="positive"):
        solutions.summarize_parcels(True)


def test_solution_ex5_nested_recursion() -> None:
    nested = [100, [250, [50, 50]], [], 300]
    assert solutions.sum_nested_ints(nested) == 750
    assert solutions.max_nesting_depth(42) == 0
    assert solutions.max_nesting_depth([]) == 1
    assert solutions.max_nesting_depth(nested) == 3

    with pytest.raises(TypeError, match="Booleans"):
        solutions.sum_nested_ints([10, True])


def test_solution_ex6_fibonacci() -> None:
    expected = [0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55]
    for idx, val in enumerate(expected):
        assert solutions.fibonacci_iter(idx) == val
        assert solutions.fibonacci_recursive(idx) == val

    # Iterative handles large n without hitting RecursionError
    assert solutions.fibonacci_iter(200) == (
        280_571_172_992_510_140_037_611_932_413_038_677_189_525
    )

    with pytest.raises(ValueError, match="non-negative"):
        solutions.fibonacci_iter(-1)
    with pytest.raises(ValueError, match="non-negative"):
        solutions.fibonacci_recursive(-3)
