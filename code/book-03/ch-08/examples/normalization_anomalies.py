"""Demonstrating update, insert, and delete anomalies in an unnormalized
flat table versus a 3NF relational hotel schema."""

from __future__ import annotations

import sqlite3


def demonstrate_flat_table_anomalies() -> dict[str, object]:
    """Show all three classic anomalies inside one flat spreadsheet table."""
    conn = sqlite3.connect(":memory:")
    conn.execute(
        """
        CREATE TABLE flat_bookings (
            booking_id INTEGER PRIMARY KEY,
            guest_name TEXT NOT NULL,
            guest_email TEXT NOT NULL,
            room_number TEXT NOT NULL,
            room_rate_yen INTEGER NOT NULL,
            check_in TEXT NOT NULL
        ) STRICT
        """
    )
    conn.executemany(
        """
        INSERT INTO flat_bookings VALUES (?, ?, ?, ?, ?, ?)
        """,
        [
            (1, "Aoi Tanaka", "aoi@old.jp", "201", 18000, "2026-05-01"),
            (2, "Aoi Tanaka", "aoi@old.jp", "305", 24000, "2026-06-10"),
        ],
    )

    # 1. Update anomaly: updating only one booking leaves conflicting emails.
    conn.execute(
        """
        UPDATE flat_bookings
        SET guest_email = 'aoi@new.jp'
        WHERE booking_id = 1
        """
    )
    distinct_emails = [
        row[0]
        for row in conn.execute(
            """
            SELECT DISTINCT guest_email
            FROM flat_bookings
            WHERE guest_name = 'Aoi Tanaka'
            ORDER BY guest_email
            """
        )
    ]

    # 2. Delete anomaly: cancelling booking 2 erases Room 305's catalog data.
    conn.execute("DELETE FROM flat_bookings WHERE booking_id = 2")
    room_305_rows = conn.execute(
        "SELECT COUNT(*) FROM flat_bookings WHERE room_number = '305'"
    ).fetchone()[0]

    # 3. Insert anomaly: registering a new room requires fake booking fields.
    insert_anomaly = False
    try:
        conn.execute(
            """
            INSERT INTO flat_bookings (booking_id, room_number, room_rate_yen)
            VALUES (3, '402', 32000)
            """
        )
    except sqlite3.IntegrityError:
        insert_anomaly = True

    conn.close()
    return {
        "conflicting_emails": distinct_emails,
        "room_305_remaining": room_305_rows,
        "insert_blocked_without_guest": insert_anomaly,
    }


def main() -> None:
    report = demonstrate_flat_table_anomalies()
    print("Update anomaly (emails for Aoi):", report["conflicting_emails"])
    print("Delete anomaly (Room 305 rows):", report["room_305_remaining"])
    print(
        "Insert anomaly (room blocked):",
        report["insert_blocked_without_guest"],
    )


if __name__ == "__main__":
    main()
