"""Milestone 2: PRAGMA foreign_keys, ON DELETE policies, and CHECKs."""

from __future__ import annotations

import sqlite3

CONSTRAINED_SCHEMA_SQL = """
CREATE TABLE guests (
    id INTEGER PRIMARY KEY,
    full_name TEXT NOT NULL CHECK (length(trim(full_name)) > 0),
    email TEXT NOT NULL UNIQUE CHECK (instr(email, '@') > 1),
    loyalty_tier TEXT NOT NULL DEFAULT 'STANDARD'
        CHECK (loyalty_tier IN ('STANDARD', 'SILVER', 'GOLD')),
    created_at TEXT NOT NULL
) STRICT;

CREATE TABLE staff (
    id INTEGER PRIMARY KEY,
    full_name TEXT NOT NULL CHECK (length(trim(full_name)) > 0),
    role TEXT NOT NULL
        CHECK (role IN ('FRONT_DESK', 'HOUSEKEEPING', 'MANAGER'))
) STRICT;

CREATE TABLE rooms (
    id INTEGER PRIMARY KEY,
    room_number TEXT NOT NULL UNIQUE CHECK (length(trim(room_number)) > 0),
    room_type TEXT NOT NULL
        CHECK (room_type IN ('STANDARD', 'DELUXE', 'SUITE')),
    capacity INTEGER NOT NULL CHECK (capacity BETWEEN 1 AND 8),
    base_rate_yen INTEGER NOT NULL CHECK (base_rate_yen > 0),
    status TEXT NOT NULL DEFAULT 'READY'
        CHECK (status IN ('READY', 'OCCUPIED', 'DIRTY', 'OUT_OF_SERVICE'))
) STRICT;

CREATE TABLE bookings (
    id INTEGER PRIMARY KEY,
    booking_code TEXT NOT NULL UNIQUE,
    guest_id INTEGER NOT NULL
        REFERENCES guests(id) ON DELETE RESTRICT,
    room_id INTEGER NOT NULL
        REFERENCES rooms(id) ON DELETE RESTRICT,
    check_in_date TEXT NOT NULL,
    check_out_date TEXT NOT NULL,
    nightly_rate_yen INTEGER NOT NULL CHECK (nightly_rate_yen > 0),
    status TEXT NOT NULL DEFAULT 'CONFIRMED'
        CHECK (status IN (
            'CONFIRMED', 'CHECKED_IN', 'CHECKED_OUT', 'CANCELLED'
        )),
    created_at TEXT NOT NULL,
    CHECK (check_out_date > check_in_date)
) STRICT;

CREATE TABLE housekeeping_tasks (
    id INTEGER PRIMARY KEY,
    room_id INTEGER NOT NULL
        REFERENCES rooms(id) ON DELETE CASCADE,
    assigned_staff_id INTEGER
        REFERENCES staff(id) ON DELETE SET NULL,
    priority TEXT NOT NULL DEFAULT 'NORMAL'
        CHECK (priority IN ('LOW', 'NORMAL', 'URGENT')),
    status TEXT NOT NULL DEFAULT 'PENDING'
        CHECK (status IN ('PENDING', 'IN_PROGRESS', 'DONE')),
    created_at TEXT NOT NULL
) STRICT;
"""


def open_constrained_db(db_path: str = ":memory:") -> sqlite3.Connection:
    """Open SQLite with foreign keys enabled and row factory configured."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(CONSTRAINED_SCHEMA_SQL)
    return conn


def main() -> None:
    conn = open_constrained_db()
    fk_state = conn.execute("PRAGMA foreign_keys").fetchone()[0]
    print("PRAGMA foreign_keys:", fk_state)
    conn.close()


if __name__ == "__main__":
    main()
