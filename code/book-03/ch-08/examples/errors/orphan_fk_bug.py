"""Intentional Bug (Debugging Lab):
1. Forgetting `PRAGMA foreign_keys = ON` in SQLite lets orphaned rows insert.
2. Omitting CHECK constraints lets negative prices and inverted dates persist.
"""

from __future__ import annotations

import sqlite3


def trigger_bug() -> None:
    """Reproduce silent relational corruption when guards are omitted."""
    conn = sqlite3.connect(":memory:")
    # BUG 1: SQLite defaults to PRAGMA foreign_keys = OFF on every connection!
    conn.executescript(
        """
        CREATE TABLE guests (
            id INTEGER PRIMARY KEY,
            email TEXT NOT NULL UNIQUE
        );

        CREATE TABLE bookings (
            id INTEGER PRIMARY KEY,
            guest_id INTEGER NOT NULL REFERENCES guests(id),
            nightly_rate_yen INTEGER NOT NULL,
            check_in_date TEXT NOT NULL,
            check_out_date TEXT NOT NULL
            -- BUG 2: No CHECK constraints on rate or date order!
        );
        """
    )

    # Guest 9999 does NOT exist, rate is negative, and checkout precedes checkin
    conn.execute(
        """
        INSERT INTO bookings
            (guest_id, nightly_rate_yen, check_in_date, check_out_date)
        VALUES (9999, -5000, '2026-07-10', '2026-07-05')
        """
    )

    row = conn.execute(
        """
        SELECT guest_id, nightly_rate_yen, check_in_date, check_out_date
        FROM bookings
        """
    ).fetchone()
    conn.close()

    if row is not None:
        raise AssertionError(
            "Database silently accepted corrupt orphan booking: "
            f"guest_id={row[0]}, rate={row[1]}, "
            f"dates={row[2]}..{row[3]}"
        )


if __name__ == "__main__":
    trigger_bug()
