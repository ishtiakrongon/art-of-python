"""Pytest verification suite for Book 3, Chapter 8."""

from __future__ import annotations

import importlib.util
import sqlite3
import sys
from pathlib import Path

import pytest

CH08_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH08_DIR / "project"
EXAMPLES_DIR = CH08_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


hs = load_module(PROJECT_DIR / "hotel_schema.py", "b03_c08_hotel_schema")
m1 = load_module(PROJECT_DIR / "m1_core_tables.py", "b03_c08_m1")
m2 = load_module(PROJECT_DIR / "m2_foreign_keys_checks.py", "b03_c08_m2")
m3 = load_module(PROJECT_DIR / "m3_audit_and_views.py", "b03_c08_m3")
ex_anom = load_module(
    EXAMPLES_DIR / "normalization_anomalies.py", "b03_c08_ex_anom"
)
ex_fk = load_module(EXAMPLES_DIR / "fk_delete_policies.py", "b03_c08_ex_fk")
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "orphan_fk_bug.py", "b03_c08_ex_bug"
)


def test_schema_creates_expected_tables_views_and_board() -> None:
    conn = hs.open_hotel_db()
    hs.seed_sample_operations(conn)
    inv = hs.schema_inventory(conn)
    assert inv["tables"] == [
        "audit_events",
        "bookings",
        "guests",
        "housekeeping_tasks",
        "rooms",
        "staff",
    ]
    assert inv["views"] == ["active_room_board"]

    board = hs.fetch_active_room_board(conn)
    assert len(board) == 3
    assert board[0].room_number == "201"
    assert board[0].booked_rate_yen == 16500
    assert board[0].base_rate_yen == 18000
    assert board[1].booking_code is None
    conn.close()


def test_constraints_reject_invalid_rates_dates_emails_and_orphans() -> None:
    conn = hs.open_hotel_db()
    hs.seed_sample_operations(conn)

    # Orphan guest_id blocked by PRAGMA foreign_keys = ON
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            """
            INSERT INTO bookings (
                booking_code, guest_id, room_id, check_in_date,
                check_out_date, nightly_rate_yen, status, created_at
            )
            VALUES (
                'BK-ORPHAN', 9999, 1, '2026-06-01', '2026-06-03',
                15000, 'CONFIRMED', '2026-05-01T00:00'
            )
            """
        )

    # Negative rate blocked by CHECK
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            """
            INSERT INTO rooms
                (room_number, room_type, capacity, base_rate_yen)
            VALUES ('999', 'STANDARD', 2, -100)
            """
        )

    # Inverted dates blocked by table CHECK
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            """
            INSERT INTO bookings (
                booking_code, guest_id, room_id, check_in_date,
                check_out_date, nightly_rate_yen, status, created_at
            )
            VALUES (
                'BK-BADDATE', 1, 2, '2026-06-10', '2026-06-05',
                20000, 'CONFIRMED', '2026-05-01T00:00'
            )
            """
        )

    # Invalid JSON payload blocked by CHECK(json_valid(payload_json))
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            """
            INSERT INTO audit_events (
                entity_type, entity_id, action, payload_json, occurred_at
            )
            VALUES ('ROOM', 1, 'UPDATED', '{not-json', '2026-05-01T12:00')
            """
        )

    conn.close()


def test_on_delete_policies_restrict_cascade_and_set_null() -> None:
    conn = hs.open_hotel_db()
    hs.seed_sample_operations(conn)

    # RESTRICT: cannot delete guest 1 who has booking 101
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("DELETE FROM guests WHERE id = 1")

    # SET NULL: deleting housekeeper (staff 2) keeps housekeeping task
    conn.execute("DELETE FROM staff WHERE id = 2")
    assigned = conn.execute(
        "SELECT assigned_staff_id FROM housekeeping_tasks WHERE room_id = 2"
    ).fetchone()[0]
    assert assigned is None

    # CASCADE: deleting unbooked room 2 cascades to its housekeeping task
    conn.execute("DELETE FROM rooms WHERE id = 2")
    remaining = conn.execute(
        "SELECT COUNT(*) FROM housekeeping_tasks WHERE room_id = 2"
    ).fetchone()[0]
    assert remaining == 0
    conn.close()


def test_snapshot_rate_survives_base_rate_change() -> None:
    conn = hs.open_hotel_db()
    hs.seed_sample_operations(conn)
    conn.execute("UPDATE rooms SET base_rate_yen = 22000 WHERE id = 1")
    board = hs.fetch_active_room_board(conn)
    assert board[0].base_rate_yen == 22000
    assert board[0].booked_rate_yen == 16500
    conn.close()


def test_examples_milestones_and_tmp_path_persistence(tmp_path: Path) -> None:
    anomalies = ex_anom.demonstrate_flat_table_anomalies()
    assert anomalies["conflicting_emails"] == ["aoi@new.jp", "aoi@old.jp"]
    assert anomalies["room_305_remaining"] == 0
    assert anomalies["insert_blocked_without_guest"] is True

    fk_demo = ex_fk.run_fk_policy_demo()
    assert fk_demo["restrict_blocked_room_delete"] is True
    assert fk_demo["notes_after_booking_cascade"] == 0
    assert fk_demo["task_staff_after_set_null"] is None

    # Milestones 1-3 compose cleanly
    c1 = sqlite3.connect(":memory:")
    m1.create_core_schema(c1)
    assert c1.execute("SELECT COUNT(*) FROM sqlite_master").fetchone()[0] >= 3
    c1.close()

    c2 = m2.open_constrained_db()
    m3.attach_audit_and_views(c2)
    assert c2.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    c2.close()

    # Verify disk file works cleanly in pytest tmp_path (no repo clutter).
    db_file = tmp_path / "hotel_ops.sqlite3"
    c_disk = hs.open_hotel_db(str(db_file))
    hs.seed_sample_operations(c_disk)
    assert len(hs.fetch_active_room_board(c_disk)) == 3
    c_disk.close()


def test_debugging_lab_reproduces_orphan_and_negative_rate_bug() -> None:
    with pytest.raises(
        AssertionError,
        match="Database silently accepted corrupt orphan booking",
    ):
        ex_bug.trigger_bug()
