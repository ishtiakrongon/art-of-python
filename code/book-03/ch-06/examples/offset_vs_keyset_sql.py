"""Compare SQLite OFFSET drift vs stable (created_at, id) keyset seek."""

from __future__ import annotations

import sqlite3


def seed_bookings() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute(
        """
        CREATE TABLE bookings (
            id TEXT PRIMARY KEY,
            created_at TEXT NOT NULL,
            guest_name TEXT NOT NULL
        )
        """
    )
    conn.execute(
        "CREATE INDEX idx_bookings_created_id "
        "ON bookings (created_at DESC, id DESC)"
    )
    rows = [
        ("bk-0005", "2026-05-05T10:00:00Z", "Emi"),
        ("bk-0004", "2026-05-04T10:00:00Z", "Daiki"),
        ("bk-0003", "2026-05-03T10:00:00Z", "Chika"),
        ("bk-0002", "2026-05-02T10:00:00Z", "Bunta"),
        ("bk-0001", "2026-05-01T10:00:00Z", "Aoi"),
    ]
    conn.executemany("INSERT INTO bookings VALUES (?, ?, ?)", rows)
    return conn


def demonstrate_keyset_stability() -> tuple[list[str], list[str]]:
    """Show keyset pagination skipping zero rows and duplicating zero rows."""
    conn = seed_bookings()

    page1 = conn.execute(
        """
        SELECT id, created_at FROM bookings
        ORDER BY created_at DESC, id DESC
        LIMIT 2
        """
    ).fetchall()

    # Concurrent insert arrives at the top of the table between Page 1 & 2!
    conn.execute(
        "INSERT INTO bookings VALUES (?, ?, ?)",
        ("bk-0006", "2026-05-06T10:00:00Z", "Fumi"),
    )

    last_id, last_created = page1[-1]
    page2 = conn.execute(
        """
        SELECT id, created_at FROM bookings
        WHERE (created_at < ?) OR (created_at = ? AND id < ?)
        ORDER BY created_at DESC, id DESC
        LIMIT 2
        """,
        (last_created, last_created, last_id),
    ).fetchall()
    conn.close()
    return [r[0] for r in page1], [r[0] for r in page2]


if __name__ == "__main__":
    p1, p2 = demonstrate_keyset_stability()
    print("Keyset Page 1:", p1)
    print("Keyset Page 2 (after concurrent insert):", p2)
