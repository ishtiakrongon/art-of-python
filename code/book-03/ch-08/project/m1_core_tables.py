"""Milestone 1: Core normalized tables (guests, rooms, bookings) in 3NF."""

from __future__ import annotations

import sqlite3

CORE_TABLES_SQL = """
CREATE TABLE guests (
    id INTEGER PRIMARY KEY,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    loyalty_tier TEXT NOT NULL DEFAULT 'STANDARD',
    created_at TEXT NOT NULL
) STRICT;

CREATE TABLE rooms (
    id INTEGER PRIMARY KEY,
    room_number TEXT NOT NULL UNIQUE,
    room_type TEXT NOT NULL,
    capacity INTEGER NOT NULL,
    base_rate_yen INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'READY'
) STRICT;

CREATE TABLE bookings (
    id INTEGER PRIMARY KEY,
    booking_code TEXT NOT NULL UNIQUE,
    guest_id INTEGER NOT NULL,
    room_id INTEGER NOT NULL,
    check_in_date TEXT NOT NULL,
    check_out_date TEXT NOT NULL,
    nightly_rate_yen INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'CONFIRMED',
    created_at TEXT NOT NULL
) STRICT;
"""


def create_core_schema(conn: sqlite3.Connection) -> None:
    """Create the three core 3NF entity tables."""
    conn.executescript(CORE_TABLES_SQL)


def main() -> None:
    conn = sqlite3.connect(":memory:")
    create_core_schema(conn)
    tables = [
        row[0]
        for row in conn.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type = 'table' ORDER BY name"
        )
    ]
    print("Core 3NF tables:", tables)
    conn.close()


if __name__ == "__main__":
    main()
