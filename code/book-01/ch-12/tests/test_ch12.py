"""Pytest verification suite for Book 1, Chapter 12 (examples & project)."""

from __future__ import annotations

import importlib.util
import sys
from decimal import Decimal
from pathlib import Path

import pytest

CH12_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH12_DIR / "project"
EXAMPLES_DIR = CH12_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


money = load_module(PROJECT_DIR / "money.py", "b01_c12_money")
m1 = load_module(PROJECT_DIR / "m1_decimal_money.py", "b01_c12_m1")
m2 = load_module(
    PROJECT_DIR / "m2_equality_hashing_ordering.py", "b01_c12_m2"
)
m3 = load_module(PROJECT_DIR / "m3_arithmetic_operators.py", "b01_c12_m3")
ex_repr = load_module(EXAMPLES_DIR / "repr_vs_str.py", "b01_c12_ex_repr")
ex_hash = load_module(
    EXAMPLES_DIR / "hash_contract_demo.py", "b01_c12_ex_hash"
)
ex_notimpl = load_module(
    EXAMPLES_DIR / "not_implemented_protocol.py", "b01_c12_ex_notimpl"
)
ex_container = load_module(
    EXAMPLES_DIR / "container_protocol.py", "b01_c12_ex_container"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "dunder_bugs.py", "b01_c12_ex_bug"
)


def test_exact_decimal_addition_avoids_float_drift() -> None:
    result = money.Money("0.10", "USD") + money.Money("0.20", "USD")
    assert result == money.Money("0.30", "USD")
    assert str(result) == "USD 0.30"
    assert repr(result) == "Money('0.30', 'USD')"


def test_rejects_float_and_bool_and_invalid_currency() -> None:
    with pytest.raises(TypeError):
        money.Money(0.10, "USD")
    with pytest.raises(TypeError):
        money.Money(True, "USD")
    with pytest.raises(ValueError):
        money.Money("10", "GBP")
    with pytest.raises(ValueError):
        money.Money("not-a-number", "USD")


def test_equality_hash_contract_and_set_deduplication() -> None:
    a = money.Money("10", "USD")
    b = money.Money("10.00", "usd")
    c = money.Money(10, "USD")
    assert a == b == c
    assert hash(a) == hash(b) == hash(c)
    assert len({a, b, c}) == 1
    assert (a == "10.00") is False


def test_ordering_and_currency_mismatch() -> None:
    low = money.Money("5.00", "USD")
    high = money.Money("12.00", "USD")
    yen = money.Money(500, "JPY")
    assert low < high
    assert high >= low
    assert sorted([high, low]) == [low, high]

    with pytest.raises(ValueError, match="Currency mismatch"):
        _ = low < yen
    with pytest.raises(ValueError, match="Currency mismatch"):
        _ = low + yen


def test_arithmetic_reflected_mul_neg_and_bool() -> None:
    unit = money.Money("4.10", "USD")
    assert unit * 3 == money.Money("12.30", "USD")
    assert 3 * unit == money.Money("12.30", "USD")
    assert unit * Decimal("0.10") == money.Money("0.41", "USD")
    assert -unit == money.Money("-4.10", "USD")
    assert bool(unit) is True
    assert bool(money.Money.zero("USD")) is False

    # Returning NotImplemented causes Python to raise TypeError
    with pytest.raises(TypeError):
        _ = unit + 5
    with pytest.raises(TypeError):
        _ = unit * 1.5
    with pytest.raises(TypeError):
        _ = unit * True


def test_sum_money_and_invoice() -> None:
    items = [
        ("Espresso", money.Money("24.50", "USD"), 2),
        ("Dripper", money.Money("18.95", "USD"), 1),
    ]
    report = money.render_invoice(items, Decimal("0.0825"), "USD")
    assert "USD 67.95" in report
    assert "USD 5.61" in report
    assert "USD 73.56" in report
    assert money.sum_money([], "JPY") == money.Money(0, "JPY")


def test_examples_and_milestones() -> None:
    assert str(ex_repr.MoneyPreview("4.50", "USD")) == "USD 4.50"
    assert ex_hash.demonstrate_hash_corruption() == (True, False)
    assert repr(3 * ex_notimpl.ScaledRate("45.00")) == "ScaledRate('135.00')"

    ledger = ex_container.ReceiptLedger(["A", "B", "C"])
    assert len(ledger) == 3
    assert ledger[1] == "B"
    assert ledger[:2] == ["A", "B"]
    assert "C" in ledger

    assert str(m1.Money(1800, "JPY")) == "¥1,800"
    assert m2.Money("10", "USD") == m2.Money("10.00", "USD")
    assert (3 * m3.Money("0.30", "USD")) == m3.Money("0.90", "USD")


def test_debugging_lab_errors() -> None:
    with pytest.raises(NotImplementedError):
        ex_bug.trigger_not_implemented_error_bug()
    with pytest.raises(TypeError, match="unhashable"):
        ex_bug.trigger_unhashable_bug()
