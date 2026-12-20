"""Milestone 1: Deterministic 2,000-row hotel dataset for query-plan labs."""

from __future__ import annotations

import sqlite3

STATUS_CYCLE = (
    "CHECKED_OUT",
    "CHECKED_OUT",
    "CHECKED_OUT",
    "CHECKED_OUT",
    "CHECKED_OUT",
    "CHECKED_OUT",
    "CHECKED_OUT",
    "CANCELLED",
    "CANCELLED",
    "CONFIRMED",
)


def seed_bookings_dataset(row_count: int = 2000) -> sqlite3.Connection:
    """Create a reproducible in-memory database with `row_count` bookings."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(
        """
        CREATE TABLE guests (
            id INTEGER PRIMARY KEY,
            email TEXT NOT NULL UNIQUE,
            loyalty_tier TEXT NOT NULL
        ) STRICT;

        CREATE TABLE bookings (
            id INTEGER PRIMARY KEY,
            booking_code TEXT NOT NULL,
            guest_id INTEGER NOT NULL,
            room_id INTEGER NOT NULL,
            status TEXT NOT NULL,
            check_in_date TEXT NOT NULL,
            nightly_rate_yen INTEGER NOT NULL
        ) STRICT;
        """
    )

    guest_rows = [
        (
            g_id,
            f"guest{g_id:04d}@hotel.jp",
            "GOLD" if g_id % 5 == 0 else "STD",
        )
        for g_id in range(1, 201)
    ]
    conn.executemany("INSERT INTO guests VALUES (?, ?, ?)", guest_rows)

    booking_rows = []
    for i in range(1, row_count + 1):
        month = (i % 12) + 1
        day = (i % 28) + 1
        status = STATUS_CYCLE[i % len(STATUS_CYCLE)]
        booking_rows.append(
            (
                i,
                f"BK-2026-{i:05d}",
                (i % 200) + 1,
                (i % 80) + 1,
                status,
                f"2026-{month:02d}-{day:02d}",
                16000 + (i % 10) * 2000,
            )
        )
    conn.executemany(
        "INSERT INTO bookings VALUES (?, ?, ?, ?, ?, ?, ?)",
        booking_rows,
    )
    conn.commit()
    return conn


def main() -> None:
    conn = seed_bookings_dataset(2000)
    total = conn.execute("SELECT COUNT(*) FROM bookings").fetchone()[0]
    confirmed = conn.execute(
        "SELECT COUNT(*) FROM bookings WHERE status = 'CONFIRMED'"
    ).fetchone()[0]
    print(f"Seeded {total} bookings ({confirmed} CONFIRMED).")
    conn.close()


if __name__ == "__main__":
    main()
