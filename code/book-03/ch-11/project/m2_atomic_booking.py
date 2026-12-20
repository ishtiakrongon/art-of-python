"""Milestone 2: BEGIN IMMEDIATE transaction guard blocking double bookings."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager


class DoubleBookingConflictError(RuntimeError):
    """Maps to HTTP 409 Conflict when dates overlap an active stay."""


@contextmanager
def immediate_transaction(conn: sqlite3.Connection) -> Iterator[None]:
    """Acquire SQLite's RESERVED write lock up front via BEGIN IMMEDIATE."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")


def create_booking_atomically(
    conn: sqlite3.Connection,
    booking_code: str,
    room_id: int,
    guest_name: str,
    check_in: str,
    check_out: str,
    nightly_rate_yen: int,
) -> int:
    """Atomically check availability, insert booking, and write audit."""
    if check_out <= check_in:
        raise ValueError("check_out must be strictly after check_in.")

    with immediate_transaction(conn):
        # Half-open stay interval [check_in, check_out):
        # overlap exists iff existing.check_in < new_out
        # AND existing.check_out > new_in.
        conflict = conn.execute(
            """
            SELECT booking_code
            FROM bookings
            WHERE room_id = ?
              AND status IN ('CONFIRMED', 'CHECKED_IN')
              AND check_in_date < ?
              AND check_out_date > ?
            LIMIT 1
            """,
            (room_id, check_out, check_in),
        ).fetchone()
        if conflict is not None:
            raise DoubleBookingConflictError(
                f"Room {room_id} already booked by {conflict[0]} "
                f"overlapping {check_in}..{check_out}."
            )

        cur = conn.execute(
            """
            INSERT INTO bookings (
                booking_code, room_id, guest_name, check_in_date,
                check_out_date, nightly_rate_yen, status
            )
            VALUES (?, ?, ?, ?, ?, ?, 'CONFIRMED')
            """,
            (
                booking_code,
                room_id,
                guest_name,
                check_in,
                check_out,
                nightly_rate_yen,
            ),
        )
        booking_id = cur.lastrowid
        assert booking_id is not None

        conn.execute(
            """
            INSERT INTO audit_events (entity_type, entity_id, action)
            VALUES ('BOOKING', ?, 'CREATED')
            """,
            (booking_id,),
        )
        return int(booking_id)
