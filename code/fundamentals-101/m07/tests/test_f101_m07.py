"""Tests for Fundamentals 101 — Module 7 (pytest Basics & Tracebacks)."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

MOD_DIR = Path(__file__).resolve().parent.parent


def _load(module_name: str, rel_path: str) -> ModuleType:
    file_path = MOD_DIR / rel_path
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


examples = _load("f101_m07_examples", "examples.py")
solutions = _load("f101_m07_solutions", "solutions.py")
receipt_crash = _load("f101_m07_receipt_crash", "errors/receipt_crash.py")


# region: aaa_and_raises_demo
def test_adult_ticket_pays_full_price() -> None:
    # Arrange
    base_yen = 1_200
    age = 30

    # Act
    price = examples.compute_ticket_price(base_yen, age)

    # Assert
    assert price == 1_200


def test_negative_age_raises_value_error() -> None:
    with pytest.raises(ValueError, match="between 0 and 130"):
        examples.compute_ticket_price(1_200, -1)


# endregion: aaa_and_raises_demo


# region: parametrize_demo
@pytest.mark.parametrize(
    ("age", "expected_yen"),
    [
        (0, 0),  # infant lower boundary
        (5, 0),  # free upper boundary
        (6, 600),  # youth lower boundary
        (17, 600),  # youth upper boundary
        (18, 1_200),  # adult lower boundary
        (64, 1_200),  # adult upper boundary
        (65, 600),  # senior lower boundary
    ],
)
def test_ticket_price_age_brackets(age: int, expected_yen: int) -> None:
    assert examples.compute_ticket_price(1_200, age) == expected_yen


# endregion: parametrize_demo


# region: tmp_path_demo
def test_save_shift_note_writes_utf8(tmp_path: Path) -> None:
    note_file = tmp_path / "shift_note.txt"
    examples.save_shift_note(note_file, " Hana ", "Restocked lobby towels")
    assert note_file.read_text(encoding="utf-8") == (
        "[Hana] Restocked lobby towels\n"
    )


def test_save_shift_note_rejects_blank_author(tmp_path: Path) -> None:
    note_file = tmp_path / "shift_note.txt"
    with pytest.raises(ValueError, match="author"):
        examples.save_shift_note(note_file, "   ", "All clear")
    assert not note_file.exists()


# endregion: tmp_path_demo


def test_receipt_crash_raises_key_error() -> None:
    with pytest.raises(KeyError, match="qty"):
        receipt_crash.run_demo()


# region: ex4_tests
@pytest.mark.parametrize(
    ("score", "expected"),
    [
        (0, "F"),
        (59, "F"),
        (60, "D"),
        (69, "D"),
        (70, "C"),
        (79, "C"),
        (80, "B"),
        (89, "B"),
        (90, "A"),
        (100, "A"),
    ],
)
def test_classify_score_boundaries(score: int, expected: str) -> None:
    assert solutions.classify_score(score) == expected


@pytest.mark.parametrize("bad_score", [-1, 101, True, False])
def test_classify_score_rejects_invalid(bad_score: int) -> None:
    with pytest.raises(ValueError):
        solutions.classify_score(bad_score)


# endregion: ex4_tests


# region: ex5_tests
def test_average_unit_price_weighted() -> None:
    orders = [
        {"qty": 1, "unit_yen": 1_000},
        {"qty": 3, "unit_yen": 200},
    ]
    # (1*1000 + 3*200) // 4 = 1600 // 4 = 400 (NOT (1000+200)//2 = 600!)
    assert solutions.average_unit_price(orders) == 400


def test_average_unit_price_rejects_bad_orders() -> None:
    with pytest.raises(ValueError, match="empty"):
        solutions.average_unit_price([])
    with pytest.raises(ValueError, match="total quantity"):
        solutions.average_unit_price([{"qty": 0, "unit_yen": 500}])
    with pytest.raises(ValueError, match="non-negative"):
        solutions.average_unit_price([{"qty": -2, "unit_yen": 500}])


# endregion: ex5_tests


# region: ex6_tests
def test_bookmarks_roundtrip_and_dedup(tmp_path: Path) -> None:
    target = tmp_path / "links.txt"
    urls = [
        " https://docs.python.org/3/ ",
        "https://docs.pytest.org/",
        "https://docs.python.org/3/",
    ]
    saved = solutions.save_bookmarks(target, urls)
    assert saved == 2
    assert solutions.load_bookmarks(target) == [
        "https://docs.python.org/3/",
        "https://docs.pytest.org/",
    ]


def test_bookmarks_invalid_url_does_not_create_file(tmp_path: Path) -> None:
    target = tmp_path / "links.txt"
    with pytest.raises(ValueError, match="Invalid HTTPS URL"):
        solutions.save_bookmarks(target, ["http://insecure.example"])
    assert not target.exists()


def test_bookmarks_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        solutions.load_bookmarks(tmp_path / "missing.txt")


def test_bookmarks_overwrite_behavior(tmp_path: Path) -> None:
    target = tmp_path / "links.txt"
    solutions.save_bookmarks(
        target, ["https://a.example", "https://b.example"]
    )
    count = solutions.save_bookmarks(target, ["https://c.example"])
    assert count == 1
    assert solutions.load_bookmarks(target) == ["https://c.example"]


# endregion: ex6_tests
