"""Milestone 1: Forward-only versioned SQL migration runner with checksums."""

from __future__ import annotations

import hashlib
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime


class MigrationChecksumError(RuntimeError):
    """Raised if an already-applied migration's SQL was altered."""


@dataclass(frozen=True, slots=True)
class Migration:
    version: int
    name: str
    sql: str

    @property
    def checksum(self) -> str:
        return hashlib.sha256(self.sql.strip().encode("utf-8")).hexdigest()


class MigrationRunner:
    """Applies forward-only SQL migrations atomically with SHA-256 checks."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn
        self._ensure_tracking_table()

    def _ensure_tracking_table(self) -> None:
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
        return {int(row[0]): str(row[1]) for row in rows}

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

            self._conn.execute("BEGIN IMMEDIATE")
            try:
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
            except BaseException:
                self._conn.execute("ROLLBACK")
                raise
            else:
                self._conn.execute("COMMIT")
                newly_applied.append(mig.version)

        return newly_applied


def _split_sql_statements(sql: str) -> list[str]:
    """Split multi-statement DDL cleanly without sqlite3.executescript's
    implicit auto-commit."""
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


def main() -> None:
    conn = sqlite3.connect(":memory:", isolation_level=None)
    runner = MigrationRunner(conn)
    migs = [
        Migration(
            1,
            "init_rooms",
            "CREATE TABLE rooms (id INTEGER PRIMARY KEY, code TEXT) STRICT;",
        )
    ]
    print("First run applied:", runner.apply_all(migs))
    print("Second run applied (idempotent):", runner.apply_all(migs))
    conn.close()


if __name__ == "__main__":
    main()
