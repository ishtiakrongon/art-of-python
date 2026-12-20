"""Intentional Bug (Debugging Lab):
1. String-formatted SQL invites SQL injection (`' OR '1'='1`).
2. Querying bookings inside a Python `for` loop causes an N+1 query storm.
"""

from __future__ import annotations

import sqlite3


def _build_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript(
        """
        CREATE TABLE guests (
            id INTEGER PRIMARY KEY,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE
        ) STRICT;

        CREATE TABLE rooms (
            id INTEGER PRIMARY KEY,
            room_number TEXT NOT NULL UNIQUE
        ) STRICT;

        CREATE TABLE bookings (
            id INTEGER PRIMARY KEY,
            room_id INTEGER NOT NULL,
            guest_id INTEGER NOT NULL
        ) STRICT;

        INSERT INTO guests VALUES
            (1, 'Aoi Tanaka', 'aoi@example.jp'),
            (2, 'Ren Sato', 'ren@example.jp'),
            (3, 'Yuki Mori', 'yuki@example.jp');

        INSERT INTO rooms VALUES
            (1, '201'), (2, '202'), (3, '305'), (4, '306'), (5, '401');

        INSERT INTO bookings VALUES
            (1, 1, 1), (2, 1, 2), (3, 3, 3), (4, 5, 1);
        """
    )
    return conn


def unsafe_find_guests(
    conn: sqlite3.Connection, raw_email: str
) -> list[tuple[int, str]]:
    """BUG 1: Never interpolate untrusted input into SQL strings!"""
    sql = f"SELECT id, email FROM guests WHERE email = '{raw_email}'"
    return list(conn.execute(sql).fetchall())


def n_plus_one_booking_counts(
    conn: sqlite3.Connection,
) -> tuple[dict[str, int], int]:
    """BUG 2: 1 query for rooms + N separate queries inside a Python loop."""
    executed_queries: list[str] = []
    conn.set_trace_callback(executed_queries.append)
    try:
        rooms = conn.execute(
            "SELECT id, room_number FROM rooms ORDER BY room_number"
        ).fetchall()
        counts: dict[str, int] = {}
        for room_id, room_number in rooms:
            row = conn.execute(
                "SELECT COUNT(*) FROM bookings WHERE room_id = ?",
                (room_id,),
            ).fetchone()
            counts[room_number] = int(row[0])
    finally:
        conn.set_trace_callback(None)
    return counts, len(executed_queries)


def trigger_bug() -> None:
    """Prove both SQL injection data leak and N+1 query explosion."""
    conn = _build_db()
    leaked = unsafe_find_guests(conn, "' OR '1'='1")
    _, query_count = n_plus_one_booking_counts(conn)
    conn.close()

    if len(leaked) > 1 or query_count > 1:
        raise AssertionError(
            f"SQLi leaked {len(leaked)} guests (expected 0) and "
            f"N+1 executed {query_count} queries for 5 rooms (expected 1)"
        )


if __name__ == "__main__":
    trigger_bug()
