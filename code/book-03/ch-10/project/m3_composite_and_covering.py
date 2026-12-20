"""Milestone 3: Composite, covering, partial, and expression indexes."""

from __future__ import annotations

import sqlite3


def apply_operational_indexes(conn: sqlite3.Connection) -> None:
    """Create targeted B-tree indexes aligned with real hotel queries."""
    conn.executescript(
        """
        -- 1. Composite index: matches (status) AND (status, check_in_date)
        CREATE INDEX idx_bookings_status_checkin
            ON bookings (status, check_in_date);

        -- 2. Covering index: answers room/rate lookups without table reads
        CREATE INDEX idx_bookings_status_checkin_cover
            ON bookings (status, check_in_date, room_id, nightly_rate_yen);

        -- 3. Partial index: tiny B-tree covering ONLY active CONFIRMED rows
        CREATE INDEX idx_bookings_confirmed_room
            ON bookings (room_id, check_in_date)
            WHERE status = 'CONFIRMED';

        -- 4. Expression index: supports case-insensitive email search
        CREATE INDEX idx_guests_email_lower
            ON guests (LOWER(email));
        """
    )
    conn.execute("ANALYZE")
