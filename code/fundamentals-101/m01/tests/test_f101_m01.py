"""Pytest suite for Fundamentals 101 — Module 1."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

MODULE_DIR = Path(__file__).resolve().parent.parent


def _load(name: str, filename: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, MODULE_DIR / filename)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


examples = _load("f101_m01_examples", "examples.py")
solutions = _load("f101_m01_solutions", "solutions.py")


def test_examples_outputs() -> None:
    assert (examples.room_rate, examples.weekend_rate) == (14_000, 12_000)
    assert examples.same_object is False
    assert (
        examples.nights,
        examples.tax_rate,
        examples.guest_name,
        examples.is_vip,
        examples.promo_code,
        examples.annual_budget,
    ) == (3, 0.10, "Hana Sato", True, None, 1_250_000)
    assert examples.bool_is_int is True
    assert examples.checked_in_count == 2
    assert examples.float_exact is False
    assert (
        examples.true_div,
        examples.floor_div,
        examples.remainder,
        examples.neg_floor,
        examples.neg_mod,
        examples.power_chain,
    ) == (3.5, 3, 1, -4, 1, 512)
    assert examples.clean_guest == "Kenji Mori"
    assert examples.currency_line == "Kenji Mori: ¥48,500"
    assert examples.percent_line == "Occupancy: 87.5%"
    assert examples.aligned_line == "[   B-402]"


def test_ex3_format_invoice() -> None:
    result = solutions.format_invoice("  Aoi Ito  ", 3, 12_000, 10)
    assert result == "Aoi Ito (3 nights): ¥39,600"


def test_ex4_format_duration() -> None:
    assert solutions.format_duration(0) == "00:00:00"
    assert solutions.format_duration(65) == "00:01:05"
    assert solutions.format_duration(3661) == "01:01:01"
    assert solutions.format_duration(360_000) == "100:00:00"
    with pytest.raises(ValueError, match="non-negative"):
        solutions.format_duration(-1)


def test_ex6_split_bill_yen() -> None:
    receipt = solutions.split_bill_yen(10_000, 10, 3)
    expected = "\n".join(
        [
            "Subtotal : ¥  10,000",
            "Tax (10%): ¥   1,000",
            "Total    : ¥  11,000",
            "Per diner: ¥   3,666 (x3)",
            "Remainder: ¥       2",
        ]
    )
    assert receipt == expected


def test_ex6_split_bill_yen_validation() -> None:
    with pytest.raises(ValueError, match="subtotal_yen"):
        solutions.split_bill_yen(-100, 10, 2)
    with pytest.raises(ValueError, match="tax_percent"):
        solutions.split_bill_yen(1000, -5, 2)
    with pytest.raises(ValueError, match="diners"):
        solutions.split_bill_yen(1000, 10, 0)
