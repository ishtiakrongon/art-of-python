"""Complete Reference: Index Tuning Lab & Automated Query Plan Verifier."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

STATUS_CYCLE = (
    "CHECKED_OUT",
    "CHECKED_OUT",
    "CHECKED_OUT",
    "CHECKED_OUT",
    "CHECKED_OUT",
    "CHECKED_OUT",
    "CHECKED_OUT",
    "CANCELLED",
    "CANCELLED",
    "CONFIRMED",
)


@dataclass(frozen=True, slots=True)
class QueryPlanReport:
    label: str
    steps: tuple[str, ...]

    @property
    def summary(self) -> str:
        return " | ".join(self.steps)

    @property
    def uses_full_scan(self) -> bool:
        return any(step.startswith("SCAN ") for step in self.steps)

    @property
    def uses_index(self) -> bool:
        return any(
            step.startswith("SEARCH ")
            and ("USING INDEX" in step or "USING COVERING INDEX" in step)
            for step in self.steps
        )

    @property
    def uses_covering_index(self) -> bool:
        return any(
            step.startswith("SEARCH ") and "USING COVERING INDEX" in step
            for step in self.steps
        )


def seed_bookings_dataset(row_count: int = 2000) -> sqlite3.Connection:
    """Create a deterministic in-memory database with `row_count` bookings."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(
        """
        CREATE TABLE guests (
            id INTEGER PRIMARY KEY,
            email TEXT NOT NULL UNIQUE,
            loyalty_tier TEXT NOT NULL
        ) STRICT;

        CREATE TABLE bookings (
            id INTEGER PRIMARY KEY,
            booking_code TEXT NOT NULL,
            guest_id INTEGER NOT NULL,
            room_id INTEGER NOT NULL,
            status TEXT NOT NULL,
            check_in_date TEXT NOT NULL,
            nightly_rate_yen INTEGER NOT NULL
        ) STRICT;
        """
    )
    conn.executemany(
        "INSERT INTO guests VALUES (?, ?, ?)",
        [
            (g, f"Guest{g:04d}@Hotel.JP", "GOLD" if g % 5 == 0 else "STD")
            for g in range(1, 201)
        ],
    )
    booking_rows = [
        (
            i,
            f"BK-2026-{i:05d}",
            (i % 200) + 1,
            (i % 80) + 1,
            STATUS_CYCLE[i % len(STATUS_CYCLE)],
            f"2026-{(i % 12) + 1:02d}-{(i % 28) + 1:02d}",
            16000 + (i % 10) * 2000,
        )
        for i in range(1, row_count + 1)
    ]
    conn.executemany(
        "INSERT INTO bookings VALUES (?, ?, ?, ?, ?, ?, ?)",
        booking_rows,
    )
    conn.commit()
    return conn


def inspect_query_plan(
    conn: sqlite3.Connection,
    label: str,
    sql: str,
    params: tuple[object, ...] = (),
) -> QueryPlanReport:
    """Execute EXPLAIN QUERY PLAN and parse plan steps into a report."""
    rows = conn.execute(f"EXPLAIN QUERY PLAN {sql}", params).fetchall()
    return QueryPlanReport(label=label, steps=tuple(str(r[3]) for r in rows))


def apply_composite_index(conn: sqlite3.Connection) -> None:
    """Add composite B-tree index on (status, check_in_date)."""
    conn.execute(
        """
        CREATE INDEX idx_bookings_status_checkin
            ON bookings (status, check_in_date)
        """
    )


def apply_covering_and_partial_indexes(conn: sqlite3.Connection) -> None:
    """Upgrade to covering, partial, and expression indexes."""
    conn.executescript(
        """
        DROP INDEX IF EXISTS idx_bookings_status_checkin;

        CREATE INDEX idx_bookings_status_checkin_cover
            ON bookings (status, check_in_date, room_id, nightly_rate_yen);

        CREATE INDEX idx_bookings_confirmed_room
            ON bookings (room_id, check_in_date)
            WHERE status = 'CONFIRMED';

        CREATE INDEX idx_guests_email_lower
            ON guests (LOWER(email));
        """
    )
    conn.execute("ANALYZE")


def run_index_tuning_lab(row_count: int = 2000) -> dict[str, QueryPlanReport]:
    """Run before/after EXPLAIN QUERY PLAN benchmarks on 2,000 bookings."""
    conn = seed_bookings_dataset(row_count)

    hot_query = (
        "SELECT room_id, nightly_rate_yen FROM bookings "
        "WHERE status = ? AND check_in_date >= ?"
    )
    prefix_miss_query = (
        "SELECT booking_code, nightly_rate_yen FROM bookings "
        "WHERE check_in_date >= ?"
    )
    partial_query = (
        "SELECT check_in_date FROM bookings "
        "WHERE status = 'CONFIRMED' AND room_id = ?"
    )
    lower_email_query = "SELECT id FROM guests WHERE LOWER(email) = ?"

    before_hot = inspect_query_plan(
        conn, "1. Hot query BEFORE index", hot_query, ("CONFIRMED", "2026-09")
    )

    apply_composite_index(conn)
    after_composite = inspect_query_plan(
        conn,
        "2. Hot query AFTER composite index",
        hot_query,
        ("CONFIRMED", "2026-09"),
    )
    prefix_miss = inspect_query_plan(
        conn,
        "3. Trailing-only check_in_date (leftmost miss)",
        prefix_miss_query,
        ("2026-09-01",),
    )

    apply_covering_and_partial_indexes(conn)
    after_covering = inspect_query_plan(
        conn,
        "4. Hot query AFTER covering index",
        hot_query,
        ("CONFIRMED", "2026-09"),
    )
    after_partial = inspect_query_plan(
        conn,
        "5. Room arrivals AFTER partial index",
        partial_query,
        (12,),
    )
    after_expr = inspect_query_plan(
        conn,
        "6. LOWER(email) AFTER expression index",
        lower_email_query,
        ("guest0042@hotel.jp",),
    )
    conn.close()
    return {
        "before_hot": before_hot,
        "after_composite": after_composite,
        "prefix_miss": prefix_miss,
        "after_covering": after_covering,
        "after_partial": after_partial,
        "after_expr": after_expr,
    }


def main() -> None:
    reports = run_index_tuning_lab(2000)
    for report in reports.values():
        print(f"{report.label}:")
        print(f"  {report.summary}")


if __name__ == "__main__":
    main()
