"""Milestone 3: Append-only audit_events and active_room_board view."""

from __future__ import annotations

import sqlite3

AUDIT_AND_VIEW_SQL = """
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


def attach_audit_and_views(conn: sqlite3.Connection) -> None:
    """Add audit logging table and operational room-board view."""
    conn.executescript(AUDIT_AND_VIEW_SQL)
