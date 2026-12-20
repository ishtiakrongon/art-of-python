"""Milestone 3: Optimistic concurrency control using a room version column."""

from __future__ import annotations

import sqlite3


class StaleVersionConflictError(RuntimeError):
    """Maps to HTTP 409 Conflict when an UPDATE sees a stale row version."""


def update_room_status_optimistic(
    conn: sqlite3.Connection,
    room_id: int,
    expected_version: int,
    new_status: str,
) -> int:
    """Compare-and-swap room status; increment version atomically."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        cur = conn.execute(
            """
            UPDATE rooms
            SET status = ?, version = version + 1
            WHERE id = ? AND version = ?
            """,
            (new_status, room_id, expected_version),
        )
        if cur.rowcount == 0:
            raise StaleVersionConflictError(
                f"Room {room_id} version mismatch: expected "
                f"v{expected_version}."
            )
        conn.execute(
            """
            INSERT INTO audit_events (entity_type, entity_id, action)
            VALUES ('ROOM', ?, ?)
            """,
            (room_id, f"STATUS->{new_status}"),
        )
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")
        return expected_version + 1
