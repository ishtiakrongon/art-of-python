"""Complete Reference: Normalized Hotel Operations Relational Schema."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass

HOTEL_SCHEMA_SQL = """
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
    booking_code TEXT NOT NULL UNIQUE CHECK (length(trim(booking_code)) > 0),
    guest_id INTEGER NOT NULL
        REFERENCES guests(id) ON DELETE RESTRICT,
    room_id INTEGER NOT NULL
        REFERENCES rooms(id) ON DELETE RESTRICT,
    check_in_date TEXT NOT NULL,
    check_out_date TEXT NOT NULL,
    -- Deliberate snapshot denormalization: preserves billed rate if
    -- rooms.base_rate_yen changes later!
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

CREATE TABLE audit_events (
    id INTEGER PRIMARY KEY,
    entity_type TEXT NOT NULL
        CHECK (entity_type IN ('GUEST', 'ROOM', 'BOOKING', 'HOUSEKEEPING')),
    entity_id INTEGER NOT NULL CHECK (entity_id > 0),
    action TEXT NOT NULL CHECK (length(trim(action)) > 0),
    actor_staff_id INTEGER
        REFERENCES staff(id) ON DELETE SET NULL,
    payload_json TEXT NOT NULL CHECK (json_valid(payload_json)),
    occurred_at TEXT NOT NULL
) STRICT;

CREATE VIEW active_room_board AS
SELECT
    r.room_number,
    r.room_type,
    r.status AS room_status,
    r.base_rate_yen,
    b.booking_code,
    g.full_name AS guest_name,
    b.nightly_rate_yen AS booked_rate_yen,
    b.check_in_date,
    b.check_out_date
FROM rooms AS r
LEFT JOIN bookings AS b
    ON b.room_id = r.id
   AND b.status IN ('CONFIRMED', 'CHECKED_IN')
LEFT JOIN guests AS g
    ON g.id = b.guest_id
ORDER BY r.room_number;
"""


@dataclass(frozen=True, slots=True)
class RoomBoardEntry:
    room_number: str
    room_type: str
    room_status: str
    base_rate_yen: int
    booking_code: str | None
    guest_name: str | None
    booked_rate_yen: int | None


def open_hotel_db(db_path: str = ":memory:") -> sqlite3.Connection:
    """Open a SQLite database with strict relational integrity enforced."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(HOTEL_SCHEMA_SQL)
    return conn


def seed_sample_operations(conn: sqlite3.Connection) -> None:
    """Populate realistic hotel operations records across all 6 tables."""
    with conn:
        conn.executemany(
            """
            INSERT INTO guests
                (id, full_name, email, loyalty_tier, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            [
                (
                    1,
                    "Aoi Tanaka",
                    "aoi@example.jp",
                    "GOLD",
                    "2026-04-01T09:00",
                ),
                (
                    2,
                    "Ren Sato",
                    "ren@example.jp",
                    "STANDARD",
                    "2026-04-02T10:15",
                ),
            ],
        )
        conn.executemany(
            "INSERT INTO staff (id, full_name, role) VALUES (?, ?, ?)",
            [
                (1, "Mika Ito", "FRONT_DESK"),
                (2, "Kenji Mori", "HOUSEKEEPING"),
            ],
        )
        conn.executemany(
            """
            INSERT INTO rooms
                (id, room_number, room_type, capacity, base_rate_yen, status)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                (1, "201", "STANDARD", 2, 18000, "OCCUPIED"),
                (2, "305", "DELUXE", 3, 28000, "DIRTY"),
                (3, "401", "SUITE", 4, 45000, "READY"),
            ],
        )
        conn.execute(
            """
            INSERT INTO bookings (
                id, booking_code, guest_id, room_id, check_in_date,
                check_out_date, nightly_rate_yen, status, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                101,
                "BK-2026-0001",
                1,
                1,
                "2026-05-01",
                "2026-05-04",
                16500,  # Locked Gold discount rate, distinct from base 18000
                "CHECKED_IN",
                "2026-04-15T14:20",
            ),
        )
        conn.execute(
            """
            INSERT INTO housekeeping_tasks
                (room_id, assigned_staff_id, priority, status, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (2, 2, "URGENT", "PENDING", "2026-05-01T11:00"),
        )
        conn.execute(
            """
            INSERT INTO audit_events (
                entity_type, entity_id, action, actor_staff_id,
                payload_json, occurred_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                "BOOKING",
                101,
                "CHECKED_IN",
                1,
                json.dumps({"room_number": "201", "rate_yen": 16500}),
                "2026-05-01T15:02",
            ),
        )


def schema_inventory(conn: sqlite3.Connection) -> dict[str, list[str]]:
    """Return sorted table and view names defined in the database."""
    tables = [
        row["name"]
        for row in conn.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type = 'table' ORDER BY name"
        )
    ]
    views = [
        row["name"]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'view' ORDER BY name"
        )
    ]
    return {"tables": tables, "views": views}


def fetch_active_room_board(conn: sqlite3.Connection) -> list[RoomBoardEntry]:
    """Read the operational room board from the active_room_board view."""
    rows = conn.execute("SELECT * FROM active_room_board").fetchall()
    return [
        RoomBoardEntry(
            room_number=row["room_number"],
            room_type=row["room_type"],
            room_status=row["room_status"],
            base_rate_yen=row["base_rate_yen"],
            booking_code=row["booking_code"],
            guest_name=row["guest_name"],
            booked_rate_yen=row["booked_rate_yen"],
        )
        for row in rows
    ]


def main() -> None:
    conn = open_hotel_db()
    seed_sample_operations(conn)
    inv = schema_inventory(conn)
    print("Tables:", ", ".join(inv["tables"]))
    print("Views:", ", ".join(inv["views"]))
    print("Active Room Board:")
    for entry in fetch_active_room_board(conn):
        if entry.booking_code is not None:
            print(
                f"  Room {entry.room_number} ({entry.room_type}, "
                f"{entry.room_status}) -> {entry.booking_code} "
                f"[{entry.guest_name}, booked ¥{entry.booked_rate_yen:,} "
                f"vs base ¥{entry.base_rate_yen:,}]"
            )
        else:
            print(
                f"  Room {entry.room_number} ({entry.room_type}, "
                f"{entry.room_status}) -> VACANT "
                f"[base ¥{entry.base_rate_yen:,}]"
            )
    conn.close()


if __name__ == "__main__":
    main()
