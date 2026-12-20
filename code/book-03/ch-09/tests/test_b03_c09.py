"""Pytest verification suite for Book 3, Chapter 9."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

CH09_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH09_DIR / "project"
EXAMPLES_DIR = CH09_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


ar = load_module(PROJECT_DIR / "analytics_repo.py", "b03_c09_analytics_repo")
m1 = load_module(PROJECT_DIR / "m1_parameterized_joins.py", "b03_c09_m1")
m2 = load_module(PROJECT_DIR / "m2_ctes_and_windows.py", "b03_c09_m2")
m3 = load_module(PROJECT_DIR / "m3_query_counter_guard.py", "b03_c09_m3")
ex_join = load_module(
    EXAMPLES_DIR / "joins_and_having.py", "b03_c09_ex_joins"
)
ex_win = load_module(EXAMPLES_DIR / "cte_and_windows.py", "b03_c09_ex_win")
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "sqli_and_n_plus_one_bug.py", "b03_c09_ex_bug"
)


def test_parameterized_lookup_defeats_sql_injection() -> None:
    conn = ar.create_seeded_analytics_db()
    repo = ar.HotelAnalyticsRepository(conn)

    guest = repo.find_guest_by_email("aoi@example.jp")
    assert guest is not None
    assert guest["full_name"] == "Aoi Tanaka"

    # Malicious SQL payload is treated strictly as a literal string value
    assert repo.find_guest_by_email("' OR '1'='1") is None
    conn.close()


def test_all_reporting_methods_execute_in_exactly_one_query() -> None:
    conn = ar.create_seeded_analytics_db()
    repo = ar.HotelAnalyticsRepository(conn)

    with ar.QueryBudgetGuard(conn, max_queries=1) as g_occ:
        summaries = repo.room_occupancy_summaries()
    assert len(g_occ.queries) == 1
    assert len(summaries) == 5
    # Room 306 only had a CANCELLED booking -> preserved by LEFT JOIN as 0
    by_room = {s.room_number: s for s in summaries}
    assert by_room["306"].booking_count == 0
    assert by_room["306"].total_revenue_yen == 0
    assert by_room["201"].total_revenue_yen == 87000

    with ar.QueryBudgetGuard(conn, max_queries=1) as g_top:
        leaders = repo.top_rooms_per_type(top_n=1)
    assert len(g_top.queries) == 1
    assert [(r.room_type, r.room_number, r.revenue_yen) for r in leaders] == [
        ("DELUXE", "305", 134000),
        ("STANDARD", "201", 87000),
        ("SUITE", "401", 84000),
    ]

    with ar.QueryBudgetGuard(conn, max_queries=1) as g_run:
        curve = repo.daily_running_revenue()
    assert len(g_run.queries) == 1
    assert curve[-1].running_total_yen == 341000

    with ar.QueryBudgetGuard(conn, max_queries=1) as g_hv:
        high_val = repo.high_value_room_types(min_revenue_yen=100000)
    assert len(g_hv.queries) == 1
    assert [h.room_type for h in high_val] == ["DELUXE", "STANDARD"]
    conn.close()


def test_query_budget_guard_catches_n_plus_one_regression() -> None:
    conn = ar.create_seeded_analytics_db()
    with (
        pytest.raises(ar.QueryBudgetExceededError, match="Executed 6 SQL"),
        ar.QueryBudgetGuard(conn, max_queries=1),
    ):
        rooms = conn.execute("SELECT id FROM rooms").fetchall()
        for row in rooms:
            conn.execute(
                "SELECT COUNT(*) FROM bookings WHERE room_id = ?",
                (row["id"],),
            ).fetchone()
    conn.close()


def test_examples_and_milestones() -> None:
    c_join = ex_join.setup_sample_db()
    inner_r, left_r = ex_join.compare_inner_and_left_joins(c_join)
    assert len(inner_r) == 2
    assert len(left_r) == 4
    assert ex_join.high_revenue_room_types(c_join, 60000) == [
        ("STANDARD", 90000)
    ]
    c_join.close()

    win_out = ex_win.run_cte_and_window_demo()
    assert win_out["ranked_rooms"][0] == ("DELUXE", "306", 84000, 1)
    assert win_out["running_totals"][-1] == ("2026-05-04", 18000, 248000)

    c_m = m1.create_seeded_analytics_db()
    assert len(m1.room_occupancy_summaries(c_m)) == 5
    with m3.QueryBudgetGuard(c_m, max_queries=2) as guard:
        assert len(m2.top_rooms_per_type(c_m, top_n=1)) == 3
        assert len(m2.daily_running_revenue(c_m)) == 4
    assert len(guard.queries) == 2
    c_m.close()


def test_debugging_lab_reproduces_sqli_and_n_plus_one() -> None:
    with pytest.raises(
        AssertionError,
        match="SQLi leaked 3 guests .* N\\+1 executed 6 queries",
    ):
        ex_bug.trigger_bug()
