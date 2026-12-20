"""Pytest verification suite for Book 3, Chapter 10."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

CH10_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH10_DIR / "project"
EXAMPLES_DIR = CH10_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


lab = load_module(PROJECT_DIR / "index_lab.py", "b03_c10_index_lab")
m1 = load_module(PROJECT_DIR / "m1_seed_dataset.py", "b03_c10_m1")
m2 = load_module(PROJECT_DIR / "m2_plan_inspector.py", "b03_c10_m2")
m3 = load_module(PROJECT_DIR / "m3_composite_and_covering.py", "b03_c10_m3")
ex_basic = load_module(
    EXAMPLES_DIR / "explain_plan_basics.py", "b03_c10_ex_basic"
)
ex_partial = load_module(
    EXAMPLES_DIR / "partial_and_covering_index.py", "b03_c10_ex_partial"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "index_defeat_bug.py", "b03_c10_ex_bug"
)


def test_deterministic_2000_row_plan_transitions() -> None:
    reports = lab.run_index_tuning_lab(2000)

    # Before indexing -> full table SCAN
    assert reports["before_hot"].uses_full_scan is True
    assert reports["before_hot"].uses_index is False

    # After composite index (status, check_in_date) -> SEARCH USING INDEX
    assert reports["after_composite"].uses_full_scan is False
    assert reports["after_composite"].uses_index is True
    assert "idx_bookings_status_checkin" in reports["after_composite"].summary

    # Skipping leftmost prefix `status` -> falls back to full table SCAN
    assert reports["prefix_miss"].uses_full_scan is True
    assert reports["prefix_miss"].uses_index is False

    # After covering index -> SEARCH USING COVERING INDEX (zero table reads!)
    assert reports["after_covering"].uses_covering_index is True
    assert (
        "idx_bookings_status_checkin_cover"
        in reports["after_covering"].summary
    )

    # Partial index hit for CONFIRMED room lookup
    assert reports["after_partial"].uses_covering_index is True
    assert "idx_bookings_confirmed_room" in reports["after_partial"].summary

    # Expression index hit for LOWER(email)
    assert reports["after_expr"].uses_index is True
    assert "idx_guests_email_lower" in reports["after_expr"].summary


def test_examples_and_milestones() -> None:
    basic = ex_basic.run_plan_comparison()
    assert basic["before"][0].startswith("SCAN bookings")
    assert "USING INDEX idx_bookings_code" in basic["standard_index"][0]
    assert (
        "USING COVERING INDEX idx_bookings_code_cover"
        in basic["covering_index"][0]
    )

    partial = ex_partial.run_partial_index_demo()
    assert "idx_confirmed_checkins" in partial["confirmed_plan"][0]
    assert partial["history_plan"][0].startswith("SCAN bookings")

    conn = m1.seed_bookings_dataset(2000)
    before = m2.inspect_query_plan(
        conn,
        "SELECT room_id, nightly_rate_yen FROM bookings "
        "WHERE status = ? AND check_in_date >= ?",
        ("CONFIRMED", "2026-08"),
    )
    assert before.uses_full_scan is True
    m3.apply_operational_indexes(conn)
    after = m2.inspect_query_plan(
        conn,
        "SELECT room_id, nightly_rate_yen FROM bookings "
        "WHERE status = ? AND check_in_date >= ?",
        ("CONFIRMED", "2026-08"),
    )
    assert after.uses_covering_index is True
    conn.close()


def test_debugging_lab_proves_index_defeat_patterns() -> None:
    with pytest.raises(AssertionError, match="Both indexes were defeated"):
        ex_bug.trigger_bug()
