"""Partial indexes keep hot operational queries fast with minimal bloat."""

from __future__ import annotations

import sqlite3


def run_partial_index_demo() -> dict[str, list[str]]:
    """Index only CONFIRMED bookings (10% of rows) instead of 100% history."""
    conn = sqlite3.connect(":memory:")
    conn.execute(
        """
        CREATE TABLE bookings (
            id INTEGER PRIMARY KEY,
            room_id INTEGER NOT NULL,
            check_in_date TEXT NOT NULL,
            status TEXT NOT NULL
        ) STRICT
        """
    )
    rows = []
    for i in range(1, 1001):
        status = "CONFIRMED" if i % 10 == 0 else "CHECKED_OUT"
        day = f"2026-05-{(i % 28) + 1:02d}"
        rows.append((i, (i % 40) + 1, day, status))
    conn.executemany("INSERT INTO bookings VALUES (?, ?, ?, ?)", rows)

    # Partial index stores only the 100 hot CONFIRMED rows (10x smaller!)
    conn.execute(
        """
        CREATE INDEX idx_confirmed_checkins
        ON bookings (check_in_date, room_id)
        WHERE status = 'CONFIRMED'
        """
    )

    confirmed_plan = [
        str(r[3])
        for r in conn.execute(
            """
            EXPLAIN QUERY PLAN
            SELECT room_id FROM bookings
            WHERE status = 'CONFIRMED' AND check_in_date >= '2026-05-20'
            """
        )
    ]
    history_plan = [
        str(r[3])
        for r in conn.execute(
            """
            EXPLAIN QUERY PLAN
            SELECT room_id FROM bookings
            WHERE status = 'CHECKED_OUT' AND check_in_date >= '2026-05-20'
            """
        )
    ]
    conn.close()
    return {"confirmed_plan": confirmed_plan, "history_plan": history_plan}


def main() -> None:
    out = run_partial_index_demo()
    print("CONFIRMED (hits partial index):", out["confirmed_plan"])
    print("CHECKED_OUT (full table scan): ", out["history_plan"])


if __name__ == "__main__":
    main()
