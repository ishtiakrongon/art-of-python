"""Complete Reference: Double-Booking Transaction Guard & Migration Runner."""

from __future__ import annotations

import hashlib
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime


class MigrationChecksumError(RuntimeError):
    """Raised when an already-applied migration's SQL was edited."""


class DoubleBookingConflictError(RuntimeError):
    """Maps to HTTP 409 Conflict when dates overlap an active stay."""


class StaleVersionConflictError(RuntimeError):
    """Maps to HTTP 409 Conflict when an optimistic UPDATE sees stale data."""


@dataclass(frozen=True, slots=True)
class Migration:
    version: int
    name: str
    sql: str

    @property
    def checksum(self) -> str:
        return hashlib.sha256(self.sql.strip().encode("utf-8")).hexdigest()


HOTEL_MIGRATIONS: list[Migration] = [
    Migration(
        version=1,
        name="init_rooms_and_bookings",
        sql="""
        CREATE TABLE rooms (
            id INTEGER PRIMARY KEY,
            room_number TEXT NOT NULL UNIQUE,
            status TEXT NOT NULL DEFAULT 'READY'
                CHECK (status IN ('READY', 'OCCUPIED', 'DIRTY', 'MAINT'))
        ) STRICT;

        CREATE TABLE bookings (
            id INTEGER PRIMARY KEY,
            booking_code TEXT NOT NULL UNIQUE,
            room_id INTEGER NOT NULL REFERENCES rooms(id) ON DELETE RESTRICT,
            guest_name TEXT NOT NULL CHECK (length(trim(guest_name)) > 0),
            check_in_date TEXT NOT NULL,
            check_out_date TEXT NOT NULL,
            nightly_rate_yen INTEGER NOT NULL CHECK (nightly_rate_yen > 0),
            status TEXT NOT NULL DEFAULT 'CONFIRMED'
                CHECK (status IN ('CONFIRMED', 'CHECKED_IN', 'CANCELLED')),
            CHECK (check_out_date > check_in_date)
        ) STRICT;
        """,
    ),
    Migration(
        version=2,
        name="add_audit_events",
        sql="""
        CREATE TABLE audit_events (
            id INTEGER PRIMARY KEY,
            entity_type TEXT NOT NULL
                CHECK (entity_type IN ('ROOM', 'BOOKING')),
            entity_id INTEGER NOT NULL CHECK (entity_id > 0),
            action TEXT NOT NULL CHECK (length(trim(action)) > 0)
        ) STRICT;
        """,
    ),
    Migration(
        version=3,
        name="expand_room_optimistic_version",
        sql="""
        -- Expand step: additive column with safe default for rolling code
        ALTER TABLE rooms
            ADD COLUMN version INTEGER NOT NULL DEFAULT 1;

        CREATE INDEX idx_bookings_room_active_dates
            ON bookings (room_id, check_in_date, check_out_date)
            WHERE status IN ('CONFIRMED', 'CHECKED_IN');
        """,
    ),
]


def open_transactional_db(db_path: str = ":memory:") -> sqlite3.Connection:
    """Open SQLite with explicit transaction control, FK guards, and WAL."""
    conn = sqlite3.connect(db_path, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")
    if db_path != ":memory:":
        conn.execute("PRAGMA journal_mode = WAL")
    return conn


@contextmanager
def immediate_transaction(conn: sqlite3.Connection) -> Iterator[None]:
    """Explicit BEGIN IMMEDIATE transaction with guaranteed rollback."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")


def _split_sql_statements(sql: str) -> list[str]:
    statements: list[str] = []
    buffer = ""
    for line in sql.splitlines(keepends=True):
        buffer += line
        if sqlite3.complete_statement(buffer):
            cleaned = buffer.strip()
            if cleaned:
                statements.append(cleaned)
            buffer = ""
    if buffer.strip():
        statements.append(buffer.strip())
    return statements


class MigrationRunner:
    """Forward-only SQL migration engine with SHA-256 checksum validation."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                checksum TEXT NOT NULL,
                applied_at TEXT NOT NULL
            ) STRICT
            """
        )

    def applied_versions(self) -> dict[int, str]:
        rows = self._conn.execute(
            "SELECT version, checksum FROM schema_migrations ORDER BY version"
        ).fetchall()
        return {int(r["version"]): str(r["checksum"]) for r in rows}

    def apply_all(self, migrations: list[Migration]) -> list[int]:
        ordered = sorted(migrations, key=lambda m: m.version)
        applied = self.applied_versions()
        newly_applied: list[int] = []

        for mig in ordered:
            if mig.version in applied:
                if applied[mig.version] != mig.checksum:
                    raise MigrationChecksumError(
                        f"Migration {mig.version:03d}_{mig.name} checksum "
                        "mismatch! Never edit an already-applied migration."
                    )
                continue

            with immediate_transaction(self._conn):
                for stmt in _split_sql_statements(mig.sql):
                    self._conn.execute(stmt)
                self._conn.execute(
                    """
                    INSERT INTO schema_migrations
                        (version, name, checksum, applied_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        mig.version,
                        mig.name,
                        mig.checksum,
                        datetime.now(UTC).isoformat(),
                    ),
                )
            newly_applied.append(mig.version)

        return newly_applied


def create_booking_atomically(
    conn: sqlite3.Connection,
    booking_code: str,
    room_id: int,
    guest_name: str,
    check_in: str,
    check_out: str,
    nightly_rate_yen: int,
) -> int:
    """Atomically guard against double booking and record booking + audit."""
    if check_out <= check_in:
        raise ValueError("check_out must be strictly after check_in.")

    with immediate_transaction(conn):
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
            code = conflict["booking_code"]
            raise DoubleBookingConflictError(
                f"Room {room_id} already booked by {code} "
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


def update_room_status_optimistic(
    conn: sqlite3.Connection,
    room_id: int,
    expected_version: int,
    new_status: str,
) -> int:
    """Update room status only if version matches; otherwise raise 409."""
    with immediate_transaction(conn):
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
    return expected_version + 1


def main() -> None:
    conn = open_transactional_db()
    runner = MigrationRunner(conn)
    applied = runner.apply_all(HOTEL_MIGRATIONS)
    rerun = runner.apply_all(HOTEL_MIGRATIONS)
    print(f"Applied migrations: {applied} (idempotent rerun: {rerun})")

    conn.execute("INSERT INTO rooms (id, room_number) VALUES (1, '201')")
    b1 = create_booking_atomically(
        conn, "BK-001", 1, "Aoi Tanaka", "2026-05-01", "2026-05-04", 18000
    )
    # Back-to-back check-in on May 4 is allowed (half-open interval!)
    b2 = create_booking_atomically(
        conn, "BK-002", 1, "Ren Sato", "2026-05-04", "2026-05-06", 18000
    )
    print(f"Booked non-overlapping stays: id={b1}, id={b2}")

    try:
        create_booking_atomically(
            conn, "BK-003", 1, "Yuki Mori", "2026-05-03", "2026-05-05", 18000
        )
    except DoubleBookingConflictError as exc:
        print(f"Double-booking blocked (409): {exc}")

    v2 = update_room_status_optimistic(
        conn, 1, expected_version=1, new_status="OCCUPIED"
    )
    print(f"Worker A updated Room 201 -> OCCUPIED (v{v2})")
    try:
        update_room_status_optimistic(
            conn, 1, expected_version=1, new_status="MAINT"
        )
    except StaleVersionConflictError as exc:
        print(f"Worker B stale update blocked (409): {exc}")
    conn.close()


if __name__ == "__main__":
    main()
