"""Tests for Fundamentals 101 — Module 6 (pathlib, JSON & Exceptions)."""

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


examples = _load("f101_m06_examples", "examples.py")
solutions = _load("f101_m06_solutions", "solutions.py")


def test_examples_pathlib_and_streaming(tmp_path: Path) -> None:
    report = examples.build_report_path(tmp_path, 2026, "shift")
    assert report.parent.is_dir()
    assert report.name == "shift.txt"

    body = "INFO: shift start\nERROR: printer jam\nERROR: badge timeout\n"
    assert examples.write_and_read_note(report, body) == body
    assert examples.count_matching_lines(report, "ERROR") == 2


def test_examples_json_exceptions_and_discount(tmp_path: Path) -> None:
    menu_file = tmp_path / "menu.json"
    sample = {"抹茶ラテ": 580, "ドリップコーヒー": 450}
    examples.save_menu_json(menu_file, sample)
    assert examples.load_menu_json(menu_file) == sample

    missing = tmp_path / "port.txt"
    assert examples.read_integer_setting(missing, default=8080) == 8080

    missing.write_text("9000\n", encoding="utf-8")
    assert examples.read_integer_setting(missing) == 9000

    missing.write_text("not-a-number", encoding="utf-8")
    with pytest.raises(ValueError, match="Expected integer"):
        examples.read_integer_setting(missing)

    assert examples.apply_discount(10_000, 15) == 8_500
    with pytest.raises(ValueError, match="between 0 and 100"):
        examples.apply_discount(10_000, 120)


def test_solution_ex3_room_rates_roundtrip(tmp_path: Path) -> None:
    target = tmp_path / "nested" / "rates.json"
    rates = {"101": 12_000, "202": 18_500}
    solutions.save_room_rates(target, rates)
    assert solutions.load_room_rates(target) == rates


def test_solution_ex4_count_log_levels(tmp_path: Path) -> None:
    log_file = tmp_path / "app.log"
    log_file.write_text(
        "# startup log\n\ninfo: booted\nERROR: disk 95%\nerror: retry\n",
        encoding="utf-8",
    )
    assert solutions.count_log_levels(log_file) == {"INFO": 1, "ERROR": 2}

    bad_log = tmp_path / "bad.log"
    bad_log.write_text("INFO: ok\nmalformed line\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Line 2"):
        solutions.count_log_levels(bad_log)

    with pytest.raises(FileNotFoundError):
        solutions.count_log_levels(tmp_path / "missing.log")


def test_solution_ex5_load_cafeteria_menu(tmp_path: Path) -> None:
    assert solutions.load_cafeteria_menu(tmp_path / "none.json") == {}

    valid = tmp_path / "menu.json"
    valid.write_text('{"Ramen": 950, "Gyoza": 420}', encoding="utf-8")
    assert solutions.load_cafeteria_menu(valid) == {
        "Ramen": 950,
        "Gyoza": 420,
    }

    broken = tmp_path / "broken.json"
    broken.write_text("{bad json", encoding="utf-8")
    with pytest.raises(ValueError, match="Invalid JSON"):
        solutions.load_cafeteria_menu(broken)

    bool_price = tmp_path / "bool.json"
    bool_price.write_text('{"Tea": true}', encoding="utf-8")
    with pytest.raises(ValueError, match="positive whole-yen"):
        solutions.load_cafeteria_menu(bool_price)


def test_solution_ex6_atomic_ledger(tmp_path: Path) -> None:
    ledger = tmp_path / "data" / "expenses.json"
    first = solutions.append_expense(ledger, "  Coffee beans ", 1_800)
    second = solutions.append_expense(ledger, "Oat milk", 650)
    assert first == [{"item": "Coffee beans", "yen": 1_800}]
    assert second == [
        {"item": "Coffee beans", "yen": 1_800},
        {"item": "Oat milk", "yen": 650},
    ]
    assert ledger.exists()
    assert not ledger.with_suffix(".tmp").exists()

    with pytest.raises(ValueError, match="empty"):
        solutions.append_expense(ledger, "   ", 500)
    with pytest.raises(ValueError, match="positive"):
        solutions.append_expense(ledger, "Tea", 0)
