"""Pytest verification suite for Book 3, Chapter 11."""

from __future__ import annotations

import importlib.util
import sqlite3
import sys
from pathlib import Path

import pytest

CH11_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH11_DIR / "project"
EXAMPLES_DIR = CH11_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


tx = load_module(PROJECT_DIR / "tx_and_migrations.py", "b03_c11_tx_mig")
m1 = load_module(PROJECT_DIR / "m1_migration_runner.py", "b03_c11_m1")
m2 = load_module(PROJECT_DIR / "m2_atomic_booking.py", "b03_c11_m2")
m3 = load_module(PROJECT_DIR / "m3_optimistic_versioning.py", "b03_c11_m3")
ex_acid = load_module(
    EXAMPLES_DIR / "acid_rollback_and_wal.py", "b03_c11_ex_acid"
)
ex_occ = load_module(
    EXAMPLES_DIR / "optimistic_lock_demo.py", "b03_c11_ex_occ"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "double_booking_bug.py", "b03_c11_ex_bug"
)


def test_migrations_idempotency_checksum_and_rollback() -> None:
    conn = tx.open_transactional_db()
    runner = tx.MigrationRunner(conn)

    assert runner.apply_all(tx.HOTEL_MIGRATIONS) == [1, 2, 3]
    # Re-running is a clean no-op
    assert runner.apply_all(tx.HOTEL_MIGRATIONS) == []

    # Editing an already-applied migration must raise MigrationChecksumError
    tampered = [
        tx.Migration(1, "init_rooms_and_bookings", "CREATE TABLE x(id INT);")
    ]
    with pytest.raises(tx.MigrationChecksumError, match="checksum mismatch"):
        runner.apply_all(tampered)

    # A failing new migration rolls back cleanly without recording version 4
    broken = [
        *tx.HOTEL_MIGRATIONS,
        tx.Migration(
            4,
            "broken_migration",
            "CREATE TABLE temp_ok (id INTEGER PRIMARY KEY) STRICT;\n"
            "SELECT * FROM nonexistent_table_boom;",
        ),
    ]
    with pytest.raises(sqlite3.OperationalError):
        runner.apply_all(broken)
    assert 4 not in runner.applied_versions()
    temp_exists = conn.execute(
        "SELECT COUNT(*) FROM sqlite_master WHERE name = 'temp_ok'"
    ).fetchone()[0]
    assert temp_exists == 0
    conn.close()


def test_atomic_double_booking_guard_and_half_open_dates(
    tmp_path: Path,
) -> None:
    db_file = tmp_path / "hotel_wal.sqlite3"
    conn_a = tx.open_transactional_db(str(db_file))
    conn_b = tx.open_transactional_db(str(db_file))

    mode = conn_a.execute("PRAGMA journal_mode").fetchone()[0]
    assert str(mode).lower() == "wal"

    tx.MigrationRunner(conn_a).apply_all(tx.HOTEL_MIGRATIONS)
    conn_a.execute("INSERT INTO rooms (id, room_number) VALUES (1, '201')")

    # Worker A books May 1..4
    tx.create_booking_atomically(
        conn_a, "BK-001", 1, "Aoi Tanaka", "2026-05-01", "2026-05-04", 18000
    )
    # Worker B books back-to-back May 4..6 -> ALLOWED!
    tx.create_booking_atomically(
        conn_b, "BK-002", 1, "Ren Sato", "2026-05-04", "2026-05-06", 18000
    )
    # Worker B tries overlapping May 3..5 -> BLOCKED with 409!
    with pytest.raises(
        tx.DoubleBookingConflictError, match="already booked by BK-001"
    ):
        tx.create_booking_atomically(
            conn_b, "BK-003", 1, "Yuki", "2026-05-03", "2026-05-05", 18000
        )

    assert conn_a.execute("SELECT COUNT(*) FROM bookings").fetchone()[0] == 2
    assert (
        conn_a.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0] == 2
    )
    conn_a.close()
    conn_b.close()


def test_optimistic_versioning_blocks_lost_update() -> None:
    conn = tx.open_transactional_db()
    tx.MigrationRunner(conn).apply_all(tx.HOTEL_MIGRATIONS)
    conn.execute("INSERT INTO rooms (id, room_number) VALUES (1, '201')")

    # Worker A succeeds: v1 -> v2
    v2 = tx.update_room_status_optimistic(conn, 1, 1, "OCCUPIED")
    assert v2 == 2

    # Worker B tries stale v1 -> rejected with StaleVersionConflictError!
    with pytest.raises(tx.StaleVersionConflictError, match="expected v1"):
        tx.update_room_status_optimistic(conn, 1, 1, "MAINT")

    # Worker B reloads v2 and retries -> succeeds: v2 -> v3
    v3 = tx.update_room_status_optimistic(conn, 1, 2, "DIRTY")
    assert v3 == 3
    row = conn.execute(
        "SELECT status, version FROM rooms WHERE id = 1"
    ).fetchone()
    assert (row["status"], row["version"]) == ("DIRTY", 3)
    conn.close()


def test_examples_and_milestones() -> None:
    acid = ex_acid.demonstrate_atomic_rollback()
    assert acid == {"bookings_left": 0, "audits_left": 0}

    occ = ex_occ.run_occ_demo()
    assert occ["worker_a_new_version"] == 2
    assert occ["worker_b_rejected"] is True
    assert occ["final_rate_yen"] == 21000

    # Verify Milestones 1-3 compose together cleanly
    c = sqlite3.connect(":memory:", isolation_level=None)
    c.execute("PRAGMA foreign_keys = ON")
    m1_runner = m1.MigrationRunner(c)
    assert m1_runner.apply_all(tx.HOTEL_MIGRATIONS) == [1, 2, 3]
    c.execute("INSERT INTO rooms (id, room_number) VALUES (1, '201')")
    bid = m2.create_booking_atomically(
        c, "BK-M2", 1, "Hana", "2026-07-01", "2026-07-03", 20000
    )
    assert bid == 1
    assert m3.update_room_status_optimistic(c, 1, 1, "OCCUPIED") == 2
    c.close()


def test_debugging_lab_reproduces_double_booking_and_partial_write() -> None:
    with pytest.raises(
        AssertionError, match="Race & partial write succeeded"
    ):
        ex_bug.trigger_bug()
