"""INNER JOIN vs LEFT JOIN and GROUP BY + HAVING in SQLite."""

from __future__ import annotations

import sqlite3


def setup_sample_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(
        """
        CREATE TABLE rooms (
            id INTEGER PRIMARY KEY,
            room_number TEXT NOT NULL UNIQUE,
            room_type TEXT NOT NULL
        ) STRICT;

        CREATE TABLE bookings (
            id INTEGER PRIMARY KEY,
            room_id INTEGER NOT NULL REFERENCES rooms(id),
            nights INTEGER NOT NULL,
            nightly_rate_yen INTEGER NOT NULL,
            status TEXT NOT NULL
        ) STRICT;

        INSERT INTO rooms (id, room_number, room_type) VALUES
            (1, '201', 'STANDARD'),
            (2, '202', 'STANDARD'),
            (3, '305', 'DELUXE'),
            (4, '401', 'SUITE');

        INSERT INTO bookings
            (room_id, nights, nightly_rate_yen, status)
        VALUES
            (1, 3, 18000, 'CHECKED_OUT'),
            (1, 2, 18000, 'CONFIRMED'),
            (3, 2, 28000, 'CHECKED_OUT'),
            (3, 1, 28000, 'CANCELLED');
        """
    )
    return conn


def compare_inner_and_left_joins(
    conn: sqlite3.Connection,
) -> tuple[list[tuple[str, int]], list[tuple[str, int]]]:
    """INNER JOIN drops vacant rooms; LEFT JOIN preserves them with 0."""
    inner_rows = [
        (row["room_number"], row["revenue_yen"])
        for row in conn.execute(
            """
            SELECT
                r.room_number,
                SUM(b.nights * b.nightly_rate_yen) AS revenue_yen
            FROM rooms AS r
            INNER JOIN bookings AS b
                ON b.room_id = r.id
               AND b.status != 'CANCELLED'
            GROUP BY r.id, r.room_number
            ORDER BY r.room_number
            """
        )
    ]

    left_rows = [
        (row["room_number"], row["revenue_yen"])
        for row in conn.execute(
            """
            SELECT
                r.room_number,
                COALESCE(SUM(b.nights * b.nightly_rate_yen), 0)
                    AS revenue_yen
            FROM rooms AS r
            LEFT JOIN bookings AS b
                ON b.room_id = r.id
               AND b.status != 'CANCELLED'
            GROUP BY r.id, r.room_number
            ORDER BY r.room_number
            """
        )
    ]
    return inner_rows, left_rows


def high_revenue_room_types(
    conn: sqlite3.Connection, min_revenue_yen: int
) -> list[tuple[str, int]]:
    """Use WHERE before grouping and HAVING after grouping."""
    return [
        (row["room_type"], row["type_revenue"])
        for row in conn.execute(
            """
            SELECT
                r.room_type,
                SUM(b.nights * b.nightly_rate_yen) AS type_revenue
            FROM rooms AS r
            INNER JOIN bookings AS b ON b.room_id = r.id
            WHERE b.status != 'CANCELLED'
            GROUP BY r.room_type
            HAVING SUM(b.nights * b.nightly_rate_yen) >= ?
            ORDER BY type_revenue DESC
            """,
            (min_revenue_yen,),
        )
    ]


def main() -> None:
    conn = setup_sample_db()
    inner_rows, left_rows = compare_inner_and_left_joins(conn)
    print("INNER JOIN (booked rooms only):", inner_rows)
    print("LEFT JOIN (all rooms preserved):", left_rows)
    print("Room types >= ¥60,000:", high_revenue_room_types(conn, 60000))
    conn.close()


if __name__ == "__main__":
    main()
