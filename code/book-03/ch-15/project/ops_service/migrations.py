"""Versioned, idempotent SQLite schema migrations and connection setup."""

from __future__ import annotations

import sqlite3

MIGRATIONS: tuple[tuple[int, str, str], ...] = (
    (
        1,
        "create_users_and_rooms",
        """
        CREATE TABLE users (
            user_id TEXT PRIMARY KEY,
            email TEXT NOT NULL UNIQUE,
            role TEXT NOT NULL CHECK (role IN ('guest', 'staff', 'admin')),
            password_hash TEXT NOT NULL
        );
        CREATE TABLE rooms (
            room_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            rate_yen INTEGER NOT NULL CHECK (rate_yen > 0)
        );
        """,
    ),
    (
        2,
        "create_bookings_and_overlap_index",
        """
        CREATE TABLE bookings (
            booking_id TEXT PRIMARY KEY,
            room_id TEXT NOT NULL REFERENCES rooms(room_id),
            owner_id TEXT NOT NULL REFERENCES users(user_id),
            check_in TEXT NOT NULL,
            check_out TEXT NOT NULL,
            status TEXT NOT NULL
                CHECK (status IN ('confirmed', 'checked_in', 'cancelled')),
            notes TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            CHECK (check_out > check_in)
        );
        CREATE INDEX idx_bookings_room_dates
            ON bookings(room_id, status, check_in, check_out);
        CREATE INDEX idx_bookings_cursor
            ON bookings(created_at, booking_id);
        """,
    ),
    (
        3,
        "create_idempotency_keys",
        """
        CREATE TABLE idempotency_keys (
            idempotency_key TEXT PRIMARY KEY,
            owner_id TEXT NOT NULL,
            request_hash TEXT NOT NULL,
            status_code INTEGER NOT NULL,
            response_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """,
    ),
)


def open_connection(db_path: str) -> sqlite3.Connection:
    """Open SQLite with explicit transaction control and foreign keys ON."""
    conn = sqlite3.connect(db_path, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    if db_path != ":memory:":
        conn.execute("PRAGMA journal_mode = WAL")
    return conn


def apply_migrations(conn: sqlite3.Connection) -> list[int]:
    """Apply all unapplied schema migrations atomically and idempotently."""
    conn.execute(
        "CREATE TABLE IF NOT EXISTS schema_migrations ("
        "version INTEGER PRIMARY KEY, "
        "name TEXT NOT NULL)"
    )
    existing = {
        int(row["version"])
        for row in conn.execute("SELECT version FROM schema_migrations")
    }
    applied: list[int] = []
    for version, name, ddl in MIGRATIONS:
        if version in existing:
            continue
        conn.execute("BEGIN IMMEDIATE")
        try:
            for stmt in ddl.strip().split(";"):
                cleaned = stmt.strip()
                if cleaned:
                    conn.execute(cleaned)
            conn.execute(
                "INSERT INTO schema_migrations (version, name) VALUES (?, ?)",
                (version, name),
            )
            conn.execute("COMMIT")
            applied.append(version)
        except Exception:
            conn.execute("ROLLBACK")
            raise
    return applied
