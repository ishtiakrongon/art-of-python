"""Demonstrating ACID Atomicity rollback and SQLite WAL configuration."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager


@contextmanager
def immediate_tx(conn: sqlite3.Connection) -> Iterator[None]:
    """Explicit BEGIN IMMEDIATE transaction with guaranteed rollback."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")


def demonstrate_atomic_rollback() -> dict[str, int]:
    """Fail the second write inside one transaction; first rolls back."""
    conn = sqlite3.connect(":memory:", isolation_level=None)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(
        """
        CREATE TABLE bookings (
            id INTEGER PRIMARY KEY,
            booking_code TEXT NOT NULL UNIQUE
        ) STRICT;

        CREATE TABLE audit_events (
            id INTEGER PRIMARY KEY,
            booking_id INTEGER NOT NULL REFERENCES bookings(id),
            action TEXT NOT NULL CHECK (length(trim(action)) > 0)
        ) STRICT;
        """
    )

    try:
        with immediate_tx(conn):
            cur = conn.execute(
                "INSERT INTO bookings (booking_code) VALUES (?)",
                ("BK-2026-0099",),
            )
            # Second write violates CHECK (length(trim(action)) > 0) -> fails!
            conn.execute(
                "INSERT INTO audit_events (booking_id, action) VALUES (?, ?)",
                (cur.lastrowid, "   "),
            )
    except sqlite3.IntegrityError:
        pass

    bookings_left = conn.execute("SELECT COUNT(*) FROM bookings").fetchone()[
        0
    ]
    audits_left = conn.execute(
        "SELECT COUNT(*) FROM audit_events"
    ).fetchone()[0]
    conn.close()
    return {"bookings_left": bookings_left, "audits_left": audits_left}


def main() -> None:
    counts = demonstrate_atomic_rollback()
    print(
        "After mid-transaction failure -> "
        f"bookings={counts['bookings_left']}, audits={counts['audits_left']}"
    )


if __name__ == "__main__":
    main()
