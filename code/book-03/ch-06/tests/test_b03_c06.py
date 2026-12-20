"""Pytest verification suite for Book 3, Chapter 6."""

from __future__ import annotations

import importlib.util
import sqlite3
import sys
from pathlib import Path

import pytest

CH06_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH06_DIR / "project"
EXAMPLES_DIR = CH06_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


qe = load_module(PROJECT_DIR / "query_engine.py", "b03_c06_query_engine")
m1 = load_module(PROJECT_DIR / "m1_filter_and_sort.py", "b03_c06_m1")
m2 = load_module(PROJECT_DIR / "m2_cursor_codec.py", "b03_c06_m2")
m3 = load_module(PROJECT_DIR / "m3_keyset_paginator.py", "b03_c06_m3")
ex_sql = load_module(
    EXAMPLES_DIR / "offset_vs_keyset_sql.py", "b03_c06_ex_offset_keyset"
)
ex_cur = load_module(
    EXAMPLES_DIR / "opaque_cursor_codec.py", "b03_c06_ex_cursor"
)
ex_allow = load_module(
    EXAMPLES_DIR / "allowlist_query_parser.py", "b03_c06_ex_allowlist"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "offset_drift_bug.py", "b03_c06_ex_bug"
)


def test_keyset_pagination_zero_duplicates_under_concurrent_insert() -> None:
    eng = qe.build_demo_engine()
    try:
        # Confirmed bookings initially (DESC created_at, id):
        # bk-0005, bk-0004 (same ts as bk-0003!), bk-0003, bk-0001
        p1 = eng.query("status=confirmed&sort=-created_at&limit=2")
        assert [i["id"] for i in p1.items] == ["bk-0005", "bk-0004"]
        assert p1.has_more is True
        assert p1.next_cursor is not None

        # New booking inserted at top before client fetches Page 2
        eng.insert_booking(
            booking_id="bk-0006",
            room_id="rm-401",
            guest_name="Fumi",
            status="confirmed",
            total_yen=66000,
            created_at="2026-05-05T09:00:00Z",
        )

        # Page 2 must cleanly resume at bk-0003 (same timestamp tie-breaker!)
        p2 = eng.query(
            f"status=confirmed&sort=-created_at&limit=2&cursor={p1.next_cursor}"
        )
        assert [i["id"] for i in p2.items] == ["bk-0003", "bk-0001"]
        assert p2.has_more is False
        assert p2.next_cursor is None
    finally:
        eng.close()


def test_sort_asc_and_numeric_filters_with_tie_breaking() -> None:
    eng = qe.build_demo_engine()
    try:
        p1 = eng.query(
            "status=confirmed&min_yen=28000&sort=total_yen&limit=2"
        )
        # bk-0001 & bk-0005 both cost 28000 -> ASC id puts bk-0001 first
        assert [i["id"] for i in p1.items] == ["bk-0001", "bk-0005"]
        assert p1.has_more is True

        p2 = eng.query(
            f"status=confirmed&min_yen=28000&sort=total_yen&limit=2&cursor={p1.next_cursor}"
        )
        assert [i["id"] for i in p2.items] == ["bk-0003", "bk-0004"]
        assert p2.has_more is False
    finally:
        eng.close()


def test_allowlist_and_limit_bounds_and_cursor_mismatch_rejected() -> None:
    eng = qe.build_demo_engine()
    try:
        with pytest.raises(qe.QueryContractError, match="Unknown query"):
            eng.query("password=123")
        with pytest.raises(qe.QueryContractError, match="Unsupported sort"):
            eng.query("sort=guest_name;DROP TABLE bookings")
        with pytest.raises(qe.QueryContractError, match="between 1 and 100"):
            eng.query("limit=1000000")
        with pytest.raises(qe.QueryContractError, match="Malformed cursor"):
            eng.query("cursor=not-valid-base64!!!")

        # Mismatched sort order cursor rejected cleanly
        p1 = eng.query("sort=-created_at&limit=1")
        with pytest.raises(qe.QueryContractError, match="does not match"):
            eng.query(f"sort=total_yen&limit=1&cursor={p1.next_cursor}")
    finally:
        eng.close()


def test_examples_and_milestones() -> None:
    p1, p2 = ex_sql.demonstrate_keyset_stability()
    assert p1 == ["bk-0005", "bk-0004"]
    assert p2 == ["bk-0003", "bk-0002"]

    tok = ex_cur.encode_cursor(
        ex_cur.CursorPosition("2026-05-04T10:00:00Z", "bk-0004", "desc")
    )
    assert ex_cur.decode_cursor(tok).tie_id == "bk-0004"

    q = ex_allow.parse_booking_query("status=confirmed&limit=10")
    assert q.limit == 10 and q.sort_column == "created_at"

    spec = m1.parse_query_spec("status=confirmed&min_yen=1000&limit=5")
    assert spec.limit == 5

    c_tok = m2.encode_keyset_cursor(
        m2.KeysetCursor("created_at", "desc", "2026-05-01T00:00:00Z", "bk-1")
    )
    dec = m2.decode_keyset_cursor(
        c_tok, expected_field="created_at", expected_dir="desc"
    )
    assert dec.tie_id == "bk-1"

    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE bookings (id TEXT, room_id TEXT, guest_name TEXT, "
        "status TEXT, total_yen INT, created_at TEXT)"
    )
    conn.execute(
        "INSERT INTO bookings VALUES (?, ?, ?, ?, ?, ?)",
        ("bk-1", "rm-1", "Aoi", "confirmed", 14000, "2026-05-01T00:00:00Z"),
    )
    items, has_more = m3.fetch_keyset_page(
        conn,
        where_clauses=[],
        params=[],
        sort_col="created_at",
        sort_dir="desc",
        limit=5,
    )
    conn.close()
    assert len(items) == 1 and has_more is False


def test_debugging_lab_offset_drift_and_unbounded_limit() -> None:
    with pytest.raises(AssertionError, match="OFFSET drift duplicated"):
        ex_bug.trigger_bug()
