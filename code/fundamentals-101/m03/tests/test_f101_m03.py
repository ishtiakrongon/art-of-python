"""Pytest suite for Fundamentals 101 — Module 3."""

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


examples = _load("f101_m03_examples", "examples.py")
solutions = _load("f101_m03_solutions", "solutions.py")


def test_examples() -> None:
    assert examples.top_floor == "RF"
    assert examples.guest_floors == ["1F", "2F", "3F", "4F"]
    assert examples.even_positions == ["B1", "2F", "4F"]
    assert examples.reversed_floors == ["RF", "4F", "3F", "2F", "1F", "B1"]
    assert examples.prices == [14_000, 9_500, 18_200, 11_000]
    assert examples.ascending == [9_500, 11_000, 14_000, 18_200]
    assert examples.working == [18_200, 14_000, 11_000, 9_500]
    assert examples.single_item == (42,)
    assert (examples.date, examples.level, examples.service) == (
        "2026-05-01",
        "WARN",
        "db-primary",
    )
    assert examples.details == ["retry", "timeout"]
    assert examples.passing_bonus == [87, 96, 81]
    assert examples.grid == [[0, 9, 0], [0, 0, 0]]


def test_ex3_bug_fixes() -> None:
    original = [2, 4, 5, 6, 8, 9]
    assert solutions.keep_odd_numbers(original) == [5, 9]
    assert original == [2, 4, 5, 6, 8, 9]

    grid = solutions.make_zero_grid(3, 2)
    grid[0][0] = 7
    assert grid == [[7, 0], [0, 0], [0, 0]]
    with pytest.raises(ValueError):
        solutions.make_zero_grid(-1, 2)


def test_ex4_deduplicate_preserve_order() -> None:
    tags = ["py", "sql", "py", "http", "sql", "json"]
    assert solutions.deduplicate_preserve_order(tags) == [
        "py",
        "sql",
        "http",
        "json",
    ]
    assert tags == ["py", "sql", "py", "http", "sql", "json"]
    assert solutions.deduplicate_preserve_order([]) == []


def test_ex5_moving_averages() -> None:
    assert solutions.moving_averages([10.0, 20.0, 30.0, 40.0], 2) == [
        15.0,
        25.0,
        35.0,
    ]
    assert solutions.moving_averages([1.0, 2.0, 4.0], 3) == [2.33]
    assert solutions.moving_averages([5.0, 6.0], 4) == []
    with pytest.raises(ValueError, match="positive"):
        solutions.moving_averages([1.0, 2.0], 0)


def test_ex6_top_k_scores() -> None:
    board = [("Kenji", 80), ("Aoi", 95), ("Hana", 80), ("Ren", 95)]
    snapshot = board.copy()
    assert solutions.top_k_scores(board, 3) == [
        ("Aoi", 95),
        ("Ren", 95),
        ("Hana", 80),
    ]
    assert board == snapshot
    assert solutions.top_k_scores(board, 0) == []
    assert solutions.top_k_scores(board, 10) == [
        ("Aoi", 95),
        ("Ren", 95),
        ("Hana", 80),
        ("Kenji", 80),
    ]
    with pytest.raises(ValueError, match="non-negative"):
        solutions.top_k_scores(board, -1)
