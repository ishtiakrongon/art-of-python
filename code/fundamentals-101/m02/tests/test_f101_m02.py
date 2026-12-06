"""Pytest suite for Fundamentals 101 — Module 2."""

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


examples = _load("f101_m02_examples", "examples.py")
solutions = _load("f101_m02_solutions", "solutions.py")


def test_examples() -> None:
    assert examples.grade_band(88, bonus=0) == "B"
    assert examples.grade_band(92) == "A"
    assert examples.grade_band(105) == "INVALID"

    assert examples.describe_http_status(201) == "success"
    assert examples.describe_http_status(403) == "auth-error"
    assert examples.describe_http_status(503) == "server-error"
    assert examples.describe_http_status(302) == "other"

    assert examples.format_roster(["Hana", "Kenji"], [201, 305]) == [
        "1. Hana -> Room 201",
        "2. Kenji -> Room 305",
    ]
    with pytest.raises(ValueError):
        examples.format_roster(["Hana", "Kenji"], [201])

    assert examples.find_first_over_budget([400, -10, 950, 1200], 900) == 2
    assert examples.find_first_over_budget([100, 200], 500) is None


def test_ex3_bug_fixes() -> None:
    assert solutions.count_valid_retries([0, 3, -1, 5, 6], 5) == 2
    assert solutions.classify_latency_ms(20) == "fast"
    assert solutions.classify_latency_ms(120) == "normal"
    assert solutions.classify_latency_ms(250) == "slow"


def test_ex4_evaluate_command() -> None:
    assert solutions.evaluate_command(["ping"]) == "PONG"
    assert solutions.evaluate_command(["echo", "hello", "world"]) == (
        "hello world"
    )
    assert solutions.evaluate_command(["echo"]) == "EMPTY"
    assert solutions.evaluate_command(["add", "12", "-5"]) == "7"
    assert solutions.evaluate_command(["add", "12", "abc"]) == "INVALID_ARGS"
    assert solutions.evaluate_command(["quit"]) == "BYE"
    assert solutions.evaluate_command(["exit"]) == "BYE"
    assert solutions.evaluate_command(["status"]) == "UNKNOWN"


def test_ex5_run_length_encode() -> None:
    assert solutions.run_length_encode("") == []
    assert solutions.run_length_encode("x") == [("x", 1)]
    assert solutions.run_length_encode("aaabbc") == [
        ("a", 3),
        ("b", 2),
        ("c", 1),
    ]
    assert solutions.run_length_encode("abba") == [
        ("a", 1),
        ("b", 2),
        ("a", 1),
    ]


def test_ex6_collatz_steps() -> None:
    assert solutions.collatz_steps(1) == 0
    assert solutions.collatz_steps(6) == 8
    assert solutions.collatz_steps(27, max_steps=10) is None
    assert solutions.collatz_steps(27, max_steps=200) == 111
    with pytest.raises(ValueError, match="positive"):
        solutions.collatz_steps(0)
    with pytest.raises(ValueError, match="non-negative"):
        solutions.collatz_steps(5, max_steps=-1)
