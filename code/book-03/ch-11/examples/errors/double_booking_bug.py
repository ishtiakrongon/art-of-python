"""Intentional Bug (Debugging Lab):
1. Check-then-act booking without a transaction lets two workers double-book
   the exact same room for overlapping dates.
2. Multi-table writes in autocommit mode leave partial corrupt data when the
   second statement fails.
"""

from __future__ import annotations

import sqlite3
import tempfile
from pathlib import Path


def trigger_bug() -> None:
    """Reproduce both non-atomic double booking and partial write corruption."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        db_path = Path(tmp_dir) / "race_demo.sqlite3"

        # Two separate connections simulating two API worker threads
        worker_a = sqlite3.connect(db_path, isolation_level=None)
        worker_b = sqlite3.connect(db_path, isolation_level=None)
        worker_a.executescript(
            """
            CREATE TABLE bookings (
                id INTEGER PRIMARY KEY,
                room_id INTEGER NOT NULL,
                check_in TEXT NOT NULL,
                check_out TEXT NOT NULL
            ) STRICT;

            CREATE TABLE audit_events (
                id INTEGER PRIMARY KEY,
                booking_id INTEGER NOT NULL,
                action TEXT NOT NULL CHECK (length(trim(action)) > 0)
            ) STRICT;
            """
        )

        # BUG 1: Both workers check availability BEFORE either inserts!
        overlap_sql = (
            "SELECT COUNT(*) FROM bookings "
            "WHERE room_id = 1 AND check_in < '2026-05-04' "
            "AND check_out > '2026-05-01'"
        )
        seen_by_a = worker_a.execute(overlap_sql).fetchone()[0]
        seen_by_b = worker_b.execute(overlap_sql).fetchone()[0]

        if seen_by_a == 0:
            worker_a.execute(
                "INSERT INTO bookings (room_id, check_in, check_out) "
                "VALUES (1, '2026-05-01', '2026-05-04')"
            )
        if seen_by_b == 0:
            # Worker B acts on stale check -> DOUBLE BOOKING!
            worker_b.execute(
                "INSERT INTO bookings (room_id, check_in, check_out) "
                "VALUES (1, '2026-05-02', '2026-05-05')"
            )

        # BUG 2: Autocommit partial write — booking persists even though
        # audit write fails immediately afterward!
        cur = worker_a.execute(
            "INSERT INTO bookings (room_id, check_in, check_out) "
            "VALUES (2, '2026-06-01', '2026-06-03')"
        )
        try:
            worker_a.execute(
                "INSERT INTO audit_events (booking_id, action) VALUES (?, ?)",
                (cur.lastrowid, ""),  # Fails CHECK!
            )
        except sqlite3.IntegrityError:
            pass

        room1_bookings = worker_a.execute(
            "SELECT COUNT(*) FROM bookings WHERE room_id = 1"
        ).fetchone()[0]
        room2_bookings = worker_a.execute(
            "SELECT COUNT(*) FROM bookings WHERE room_id = 2"
        ).fetchone()[0]
        audits = worker_a.execute(
            "SELECT COUNT(*) FROM audit_events"
        ).fetchone()[0]

        worker_a.close()
        worker_b.close()

        if room1_bookings == 2 and room2_bookings == 1 and audits == 0:
            raise AssertionError(
                f"Race & partial write succeeded! room1={room1_bookings} "
                f"overlapping bookings, room2={room2_bookings} unaudited "
                f"booking (audits={audits})"
            )


if __name__ == "__main__":
    trigger_bug()
