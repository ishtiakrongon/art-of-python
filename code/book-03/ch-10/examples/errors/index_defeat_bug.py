"""Intentional Bug (Debugging Lab):
1. Wrapping an indexed column in LOWER(email) defeats the B-tree index.
2. Filtering only the trailing column of a composite index (status, check_in)
   violates the leftmost-prefix rule and triggers a full table SCAN!
"""

from __future__ import annotations

import sqlite3


def _plan(conn: sqlite3.Connection, sql: str) -> str:
    rows = conn.execute(f"EXPLAIN QUERY PLAN {sql}").fetchall()
    return " | ".join(str(r[3]) for r in rows)


def trigger_bug() -> None:
    """Prove both anti-patterns force SQLite back to full table SCANs."""
    conn = sqlite3.connect(":memory:")
    conn.executescript(
        """
        CREATE TABLE guests (
            id INTEGER PRIMARY KEY,
            email TEXT NOT NULL
        ) STRICT;
        CREATE INDEX idx_guests_email ON guests (email);

        CREATE TABLE bookings (
            id INTEGER PRIMARY KEY,
            status TEXT NOT NULL,
            check_in_date TEXT NOT NULL
        ) STRICT;
        CREATE INDEX idx_bookings_status_date
            ON bookings (status, check_in_date);
        """
    )

    # BUG 1: Non-sargable function call LOWER(email) defeats idx_guests_email
    func_plan = _plan(
        conn,
        "SELECT id FROM guests WHERE LOWER(email) = 'aoi@example.jp'",
    )

    # BUG 2: Skipping leftmost column `status` defeats composite index
    prefix_miss_plan = _plan(
        conn,
        "SELECT id FROM bookings WHERE check_in_date >= '2026-06-01'",
    )
    conn.close()

    if "SCAN guests" in func_plan and "SCAN bookings" in prefix_miss_plan:
        raise AssertionError(
            "Both indexes were defeated! "
            f"LOWER(email) plan='{func_plan}'; "
            f"prefix-miss plan='{prefix_miss_plan}'"
        )


if __name__ == "__main__":
    trigger_bug()
