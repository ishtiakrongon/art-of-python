"""Comparing ON DELETE RESTRICT, CASCADE, and SET NULL with SQLite FKs."""

from __future__ import annotations

import sqlite3


def run_fk_policy_demo() -> dict[str, object]:
    """Verify all three foreign-key deletion policies on one connection."""
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(
        """
        CREATE TABLE rooms (
            id INTEGER PRIMARY KEY,
            room_number TEXT NOT NULL UNIQUE
        ) STRICT;

        CREATE TABLE staff (
            id INTEGER PRIMARY KEY,
            full_name TEXT NOT NULL
        ) STRICT;

        CREATE TABLE bookings (
            id INTEGER PRIMARY KEY,
            room_id INTEGER NOT NULL
                REFERENCES rooms(id) ON DELETE RESTRICT
        ) STRICT;

        CREATE TABLE booking_notes (
            id INTEGER PRIMARY KEY,
            booking_id INTEGER NOT NULL
                REFERENCES bookings(id) ON DELETE CASCADE,
            note TEXT NOT NULL
        ) STRICT;

        CREATE TABLE housekeeping_tasks (
            id INTEGER PRIMARY KEY,
            room_id INTEGER NOT NULL
                REFERENCES rooms(id) ON DELETE RESTRICT,
            assigned_staff_id INTEGER
                REFERENCES staff(id) ON DELETE SET NULL,
            status TEXT NOT NULL
        ) STRICT;
        """
    )

    conn.execute("INSERT INTO rooms (id, room_number) VALUES (1, '301')")
    conn.execute(
        "INSERT INTO staff (id, full_name) VALUES (10, 'Kenji Sato')"
    )
    conn.execute("INSERT INTO bookings (id, room_id) VALUES (100, 1)")
    conn.execute(
        "INSERT INTO booking_notes (booking_id, note) VALUES (100, 'VIP')"
    )
    conn.execute(
        """
        INSERT INTO housekeeping_tasks (room_id, assigned_staff_id, status)
        VALUES (1, 10, 'PENDING')
        """
    )

    # 1. RESTRICT blocks deleting a room while bookings reference it.
    restrict_blocked = False
    try:
        conn.execute("DELETE FROM rooms WHERE id = 1")
    except sqlite3.IntegrityError:
        restrict_blocked = True

    # 2. CASCADE removes child notes automatically when booking is deleted.
    conn.execute("DELETE FROM bookings WHERE id = 100")
    remaining_notes = conn.execute(
        "SELECT COUNT(*) FROM booking_notes"
    ).fetchone()[0]

    # 3. SET NULL preserves the task row when assigned staff leaves.
    conn.execute("DELETE FROM staff WHERE id = 10")
    task_staff = conn.execute(
        "SELECT assigned_staff_id FROM housekeeping_tasks"
    ).fetchone()[0]

    conn.close()
    return {
        "restrict_blocked_room_delete": restrict_blocked,
        "notes_after_booking_cascade": remaining_notes,
        "task_staff_after_set_null": task_staff,
    }


def main() -> None:
    result = run_fk_policy_demo()
    print(
        "RESTRICT blocked room delete:",
        result["restrict_blocked_room_delete"],
    )
    print("Notes left after CASCADE:", result["notes_after_booking_cascade"])
    print(
        "Task staff_id after SET NULL:", result["task_staff_after_set_null"]
    )


if __name__ == "__main__":
    main()
