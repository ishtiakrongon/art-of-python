"""Pytest suite for Fundamentals 101 — Module 4."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

MODULE_DIR = Path(__file__).resolve().parent.parent


def _load(name: str, filename: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, MODULE_DIR / filename)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


examples = _load("f101_m04_examples", "examples.py")
solutions = _load("f101_m04_solutions", "solutions.py")


def test_examples() -> None:
    assert examples.suite_rate == 25_000
    assert examples.seasonal == {
        "standard": 12_000,
        "deluxe": 21_000,
        "suite": 32_000,
    }
    assert examples.labels == [
        "towels=42",
        "slippers=8",
        "tea_bags=120",
        "robes=5",
    ]
    assert examples.low_stock == {"slippers": 8, "robes": 5}
    assert examples.all_staff == {"Hana", "Kenji", "Aoi", "Ren", "Yuki"}
    assert examples.double_shift == {"Aoi"}
    assert examples.morning_only == {"Hana", "Kenji"}
    assert examples.single_shift == {"Hana", "Kenji", "Ren", "Yuki"}
    assert examples.by_room == {"204": ["T-01", "T-03"], "305": ["T-02"]}
    assert examples.vip_tickets == ["T-01", "T-03"]


def test_ex3_prune_and_label() -> None:
    stock = {"soap": 20, "tea": 3, "towels": 15}
    notes = {"soap": "organic"}
    result = solutions.prune_and_label(stock, notes, min_qty=10)
    assert result == {"soap": "20 (organic)", "towels": "15 (standard)"}
    assert stock == {"soap": 20, "tea": 3, "towels": 15}


def test_ex4_word_frequencies() -> None:
    sample = "Clean code, clean mind! Code clean; test often."
    assert solutions.word_frequencies(sample) == {
        "clean": 3,
        "code": 2,
        "mind": 1,
        "test": 1,
        "often": 1,
    }
    assert solutions.word_frequencies("... !!!") == {}


def test_ex5_group_by_department() -> None:
    records = [
        {"name": "Kenji", "department": "Ops"},
        {"name": "Hana", "department": "Front Desk"},
        {"name": "Aoi", "department": "Ops"},
    ]
    assert solutions.group_by_department(records) == {
        "Ops": ["Aoi", "Kenji"],
        "Front Desk": ["Hana"],
    }
    assert solutions.group_by_department([]) == {}


def test_ex6_diff_inventories() -> None:
    current = {"towels": 40, "robes": 12, "old_keycards": 50}
    target = {"towels": 60, "robes": 10, "slippers": 25}
    to_order, surplus, discontinued = solutions.diff_inventories(
        current, target
    )
    assert to_order == {"towels": 20, "slippers": 25}
    assert surplus == {"robes": 2}
    assert discontinued == ["old_keycards"]
