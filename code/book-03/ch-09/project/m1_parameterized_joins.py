"""Milestone 1: Strictly parameterized joins and room occupancy summaries."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class RoomOccupancySummary:
    room_number: str
    room_type: str
    booking_count: int
    total_nights: int
    total_revenue_yen: int


def create_seeded_analytics_db() -> sqlite3.Connection:
    """Create an in-memory hotel analytics dataset for Chapters 9 demos."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(
        """
        CREATE TABLE guests (
            id INTEGER PRIMARY KEY,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            loyalty_tier TEXT NOT NULL
        ) STRICT;

        CREATE TABLE rooms (
            id INTEGER PRIMARY KEY,
            room_number TEXT NOT NULL UNIQUE,
            room_type TEXT NOT NULL,
            base_rate_yen INTEGER NOT NULL
        ) STRICT;

        CREATE TABLE bookings (
            id INTEGER PRIMARY KEY,
            booking_code TEXT NOT NULL UNIQUE,
            guest_id INTEGER NOT NULL REFERENCES guests(id),
            room_id INTEGER NOT NULL REFERENCES rooms(id),
            check_in_date TEXT NOT NULL,
            nights INTEGER NOT NULL CHECK (nights > 0),
            nightly_rate_yen INTEGER NOT NULL CHECK (nightly_rate_yen > 0),
            status TEXT NOT NULL
        ) STRICT;

        INSERT INTO guests VALUES
            (1, 'Aoi Tanaka', 'aoi@example.jp', 'GOLD'),
            (2, 'Ren Sato', 'ren@example.jp', 'SILVER'),
            (3, 'Yuki Mori', 'yuki@example.jp', 'STANDARD');

        INSERT INTO rooms VALUES
            (1, '201', 'STANDARD', 18000),
            (2, '202', 'STANDARD', 18000),
            (3, '305', 'DELUXE',   28000),
            (4, '306', 'DELUXE',   28000),
            (5, '401', 'SUITE',    45000);

        INSERT INTO bookings VALUES
            (1, 'BK-01', 1, 1, '2026-05-01', 2, 16500, 'CHECKED_OUT'),
            (2, 'BK-02', 2, 1, '2026-05-04', 3, 18000, 'CONFIRMED'),
            (3, 'BK-03', 3, 2, '2026-05-02', 2, 18000, 'CHECKED_OUT'),
            (4, 'BK-04', 1, 3, '2026-05-01', 3, 26000, 'CHECKED_OUT'),
            (5, 'BK-05', 2, 4, '2026-05-03', 1, 28000, 'CANCELLED'),
            (6, 'BK-06', 3, 3, '2026-05-05', 2, 28000, 'CONFIRMED'),
            (7, 'BK-07', 1, 5, '2026-05-02', 2, 42000, 'CHECKED_IN');
        """
    )
    return conn


def find_guest_by_email(
    conn: sqlite3.Connection, email: str
) -> dict[str, object] | None:
    """Fetch a guest safely using positional `?` parameter binding."""
    row = conn.execute(
        """
        SELECT id, full_name, email, loyalty_tier
        FROM guests
        WHERE email = ?
        """,
        (email,),
    ).fetchone()
    return dict(row) if row is not None else None


def room_occupancy_summaries(
    conn: sqlite3.Connection,
) -> list[RoomOccupancySummary]:
    """Compute per-room active bookings and revenue in ONE LEFT JOIN."""
    rows = conn.execute(
        """
        SELECT
            r.room_number,
            r.room_type,
            COUNT(b.id) AS booking_count,
            COALESCE(SUM(b.nights), 0) AS total_nights,
            COALESCE(SUM(b.nights * b.nightly_rate_yen), 0)
                AS total_revenue_yen
        FROM rooms AS r
        LEFT JOIN bookings AS b
            ON b.room_id = r.id
           AND b.status != 'CANCELLED'
        GROUP BY r.id, r.room_number, r.room_type
        ORDER BY r.room_number
        """
    ).fetchall()
    return [
        RoomOccupancySummary(
            room_number=row["room_number"],
            room_type=row["room_type"],
            booking_count=row["booking_count"],
            total_nights=row["total_nights"],
            total_revenue_yen=row["total_revenue_yen"],
        )
        for row in rows
    ]


def main() -> None:
    conn = create_seeded_analytics_db()
    print("Safe lookup:", find_guest_by_email(conn, "aoi@example.jp"))
    print("Injection attempt:", find_guest_by_email(conn, "' OR '1'='1"))
    for item in room_occupancy_summaries(conn):
        print(
            f"  Room {item.room_number} ({item.room_type}): "
            f"{item.booking_count} stays, ¥{item.total_revenue_yen:,}"
        )
    conn.close()


if __name__ == "__main__":
    main()
