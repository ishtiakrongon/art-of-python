"""Reading SQLite EXPLAIN QUERY PLAN: SCAN vs SEARCH vs COVERING INDEX."""

from __future__ import annotations

import sqlite3


def explain_details(
    conn: sqlite3.Connection, sql: str, params: tuple[object, ...] = ()
) -> list[str]:
    """Return the human-readable detail strings from EXPLAIN QUERY PLAN."""
    rows = conn.execute(f"EXPLAIN QUERY PLAN {sql}", params).fetchall()
    return [str(row[3]) for row in rows]


def run_plan_comparison() -> dict[str, list[str]]:
    """Show SCAN -> USING INDEX -> USING COVERING INDEX transitions."""
    conn = sqlite3.connect(":memory:")
    conn.execute(
        """
        CREATE TABLE bookings (
            id INTEGER PRIMARY KEY,
            booking_code TEXT NOT NULL,
            room_id INTEGER NOT NULL,
            nightly_rate_yen INTEGER NOT NULL
        ) STRICT
        """
    )
    conn.executemany(
        "INSERT INTO bookings VALUES (?, ?, ?, ?)",
        [(i, f"BK-{i:05d}", (i % 50) + 1, 18000) for i in range(1, 1001)],
    )

    lookup_sql = (
        "SELECT room_id, nightly_rate_yen FROM bookings "
        "WHERE booking_code = ?"
    )
    before_index = explain_details(conn, lookup_sql, ("BK-00750",))

    conn.execute("CREATE INDEX idx_bookings_code ON bookings (booking_code)")
    with_standard_index = explain_details(conn, lookup_sql, ("BK-00750",))

    conn.execute("DROP INDEX idx_bookings_code")
    conn.execute(
        """
        CREATE INDEX idx_bookings_code_cover
        ON bookings (booking_code, room_id, nightly_rate_yen)
        """
    )
    with_covering_index = explain_details(conn, lookup_sql, ("BK-00750",))

    conn.close()
    return {
        "before": before_index,
        "standard_index": with_standard_index,
        "covering_index": with_covering_index,
    }


def main() -> None:
    plans = run_plan_comparison()
    print("Before index:  ", plans["before"])
    print("Standard index:", plans["standard_index"])
    print("Covering index:", plans["covering_index"])


if __name__ == "__main__":
    main()
